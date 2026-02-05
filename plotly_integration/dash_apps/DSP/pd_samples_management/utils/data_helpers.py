"""Database query helpers for PD Samples Management app."""
from typing import List, Optional
from plotly_integration.models import LimsSampleAnalysis, LimsDnAssignment
import pandas as pd


def get_all_pd_samples() -> List[dict]:
    """
    Get all PD samples with related data for table display.

    Returns:
        List of PD sample dictionaries
    """
    samples = LimsSampleAnalysis.objects.filter(
        sample_type=3  # PD type
    ).select_related("dn").all()

    df = pd.DataFrame([{
        "sample_id": s.sample_id,
        "project_id": s.project_id or "",
        "dn": f"DN{s.dn.dn}" if s.dn else "",
        "description": s.description or "",
        "sample_date": s.sample_date.strftime("%Y-%m-%d") if s.sample_date else "",
        "a280": s.a280_result if s.a280_result else "",
        "analyst": s.analyst or "",
        "status": s.status or "In Progress",
        "notes": s.notes or "",
    } for s in samples])

    if df.empty:
        return []

    # Sort by sample_id descending
    df = df.sort_values(by="sample_id", ascending=False)
    return df.to_dict("records")


def get_next_pd_number() -> int:
    """
    Get the next available PD sample number.

    Returns:
        Next PD number
    """
    last = LimsSampleAnalysis.objects.filter(
        sample_id__startswith="PD"
    ).order_by("-sample_id").first()

    if last and last.sample_id[2:].isdigit():
        return int(last.sample_id[2:])
    return 0


def get_available_dns() -> List[dict]:
    """
    Get all DNs for dropdown options.

    Returns:
        List of DN option dictionaries
    """
    dns = LimsDnAssignment.objects.all().order_by("-dn")[:100]  # Last 100 DNs
    return [
        {
            "label": f"DN{dn.dn} - {dn.project_id or 'No Project'} - {dn.unit_operation or 'N/A'}",
            "value": dn.dn
        }
        for dn in dns
    ]


def get_pd_sample_by_id(sample_id: str) -> Optional[LimsSampleAnalysis]:
    """
    Get a specific PD sample by ID.

    Args:
        sample_id: Sample ID to query

    Returns:
        LimsSampleAnalysis object or None
    """
    try:
        return LimsSampleAnalysis.objects.get(sample_id=sample_id)
    except LimsSampleAnalysis.DoesNotExist:
        return None


def get_unique_project_ids() -> List[str]:
    """
    Get unique project IDs from PD samples.

    Returns:
        List of unique project IDs
    """
    projects = LimsSampleAnalysis.objects.filter(
        sample_type=3,
        project_id__isnull=False
    ).exclude(project_id="").values_list("project_id", flat=True).distinct()

    return sorted(list(projects))


def get_unique_dn_numbers() -> List[dict]:
    """
    Get unique DN numbers from PD samples.

    Returns:
        List of DN option dictionaries
    """
    samples = LimsSampleAnalysis.objects.filter(
        sample_type=3,
        dn__isnull=False
    ).select_related("dn").distinct()

    dn_set = set()
    for sample in samples:
        if sample.dn:
            dn_set.add(sample.dn.dn)

    dns = LimsDnAssignment.objects.filter(dn__in=dn_set).order_by("-dn")

    return [
        {
            "label": f"DN{dn.dn}",
            "value": f"DN{dn.dn}"
        }
        for dn in dns
    ]


def get_sample_lineage(sample_id: str) -> dict:
    """
    Get the full lineage for a PD sample.
    Recursively traces back through all previous experiments.

    Args:
        sample_id: PD sample ID to trace

    Returns:
        Dictionary containing nodes and edges for flowchart visualization
    """
    from plotly_integration.models import LimsSourceMaterial, LimsUpstreamSamples, USPBioreactorRun

    nodes = []
    edges = []
    visited_samples = set()  # Prevent infinite loops

    def _trace_sample_recursive(sample: LimsSampleAnalysis, is_root: bool = True):
        """
        Recursively trace a sample's lineage.

        Args:
            sample: LimsSampleAnalysis object to trace
            is_root: Whether this is the root sample (don't add analytical results for non-root)
        """
        if sample.sample_id in visited_samples:
            return  # Already processed this sample

        visited_samples.add(sample.sample_id)

        # Determine sample type for display
        if sample.sample_type == 3:  # PD sample
            sample_node_type = "PD"
            node_prefix = "pd"
        elif sample.sample_type == 1:  # UP sample
            sample_node_type = "UP"
            node_prefix = "up"
        elif sample.sample_type == 2:  # FB sample
            sample_node_type = "FB"
            node_prefix = "fb"
        else:
            sample_node_type = "Other"
            node_prefix = "other"

        # Add sample node
        nodes.append({
            "id": f"{node_prefix}_{sample.sample_id}",
            "label": sample.sample_id,
            "type": sample_node_type,
            "data": {
                "Project": sample.project_id or "N/A",
                "Description": sample.description or "",
                "Date": sample.sample_date.strftime("%Y-%m-%d") if sample.sample_date else "",
                "A280": f"{sample.a280_result} mg/mL" if sample.a280_result else "N/A",
                "Analyst": sample.analyst or "",
                "Status": sample.status or ""
            }
        })

        # If this sample has a DN (it's a PD output), trace back through the DN
        if sample.dn:
            dn = sample.dn
            dn_id = f"dn_{dn.dn}"

            # Add DN node if not already added
            if not any(n["id"] == dn_id for n in nodes):
                # Add Input/Output PD info to DN node data
                dn_node_data = {
                    "Project": dn.project_id or "",
                    "Unit Operation": dn.unit_operation or "",
                    "Created By": dn.created_by.username if dn.created_by else "",
                    "Assigned To": dn.assigned_to.username if dn.assigned_to else "",
                    "Status": dn.status or "",
                }

                # Add Input PD if available
                if dn.input_pd_sample:
                    dn_node_data["Input PD"] = dn.input_pd_sample.sample_id

                # Add Output PD if available
                if dn.output_pd_sample:
                    dn_node_data["Output PD"] = dn.output_pd_sample.sample_id

                if dn.notes:
                    dn_node_data["Notes"] = dn.notes

                nodes.append({
                    "id": dn_id,
                    "label": f"DN{dn.dn}",
                    "type": "DN",
                    "data": dn_node_data
                })

            # Edge from DN to this PD sample (output)
            edges.append({"source": dn_id, "target": f"{node_prefix}_{sample.sample_id}", "label": "Output"})

            # If DN has an explicit Input PD, trace and link it
            if dn.input_pd_sample:
                input_pd = dn.input_pd_sample
                _trace_sample_recursive(input_pd, is_root=False)
                # Edge from Input PD to DN
                edges.append({"source": f"pd_{input_pd.sample_id}", "target": dn_id, "label": "Input PD"})

            # If DN has an explicit Output PD (different from current sample), trace and link it
            if dn.output_pd_sample and dn.output_pd_sample.sample_id != sample.sample_id:
                output_pd = dn.output_pd_sample
                _trace_sample_recursive(output_pd, is_root=False)
                # Edge from DN to Output PD
                edges.append({"source": dn_id, "target": f"pd_{output_pd.sample_id}", "label": "Output PD"})

            # Trace back to Source Material
            sm = dn.source_material
            if sm:
                sm_id = f"sm_{sm.sm_id}"

                # Add SM node if not already added
                if not any(n["id"] == sm_id for n in nodes):
                    nodes.append({
                        "id": sm_id,
                        "label": f"SM{sm.sm_id}",
                        "type": "SM",
                        "data": {
                            "Name": sm.name or "",
                            "Project": sm.project_id or "",
                            "Description": sm.source_description or "",
                            "Volume": f"{sm.source_volume} mL" if sm.source_volume else "N/A",
                            "Concentration": f"{sm.final_concentration} mg/mL" if sm.final_concentration else "N/A",
                            "pH": str(sm.final_pH) if sm.final_pH else "N/A",
                            "Conductivity": f"{sm.final_conductivity} mS/cm" if sm.final_conductivity else "N/A",
                            "Created By": sm.created_by.username if sm.created_by else ""
                        }
                    })

                # Edge from SM to DN
                edges.append({"source": sm_id, "target": dn_id, "label": "Input Material"})

                # Trace to input samples (UP/FB/PD samples used in SM)
                input_samples = sm.samples.all()
                for idx, input_sample in enumerate(input_samples):
                    # RECURSIVE CALL: If input sample is a PD sample, trace it back further
                    if input_sample.sample_type == 3:  # This is a PD sample used as input
                        _trace_sample_recursive(input_sample, is_root=False)
                        # Edge from this PD to SM
                        edges.append({"source": f"pd_{input_sample.sample_id}", "target": sm_id, "label": f"Input {idx+1}"})
                    else:
                        # Regular UP/FB sample
                        input_prefix = "up" if input_sample.sample_type == 1 else "fb"
                        input_id = f"input_{input_sample.sample_id}"

                        if not any(n["id"] == input_id for n in nodes):
                            nodes.append({
                                "id": input_id,
                                "label": input_sample.sample_id,
                                "type": "UP" if input_sample.sample_type == 1 else "FB",
                                "data": {
                                    "Project": input_sample.project_id or "",
                                    "Description": input_sample.description or "",
                                    "Date": input_sample.sample_date.strftime("%Y-%m-%d") if input_sample.sample_date else "",
                                    "Analyst": input_sample.analyst or "",
                                    "A280": f"{input_sample.a280_result} mg/mL" if input_sample.a280_result else "N/A"
                                }
                            })

                        edges.append({"source": input_id, "target": sm_id, "label": f"Input {idx+1}"})

                        # Trace UP/FB samples to bioreactor runs
                        if input_sample.up:
                            up_sample = input_sample.up
                            usp_id = f"usp_{input_sample.sample_id}"

                            if not any(n["id"] == usp_id for n in nodes):
                                nodes.append({
                                    "id": usp_id,
                                    "label": f"Bioreactor",
                                    "type": "USP",
                                    "data": {
                                        "Sample": input_sample.sample_id,
                                        "Vessel": up_sample.vessel_type or "",
                                        "Project": up_sample.project or "",
                                        "Cell Line": up_sample.cell_line or "",
                                        "Culture Days": str(up_sample.culture_duration) if up_sample.culture_duration else "N/A",
                                        "Harvest Date": up_sample.harvest_date.strftime("%Y-%m-%d") if up_sample.harvest_date else "",
                                        "Titer (Octet)": f"{up_sample.hf_octet_titer} g/L" if up_sample.hf_octet_titer else "N/A",
                                        "Titer (ProA)": f"{up_sample.pro_aqa_hf_titer} g/L" if up_sample.pro_aqa_hf_titer else "N/A"
                                    }
                                })

                            edges.append({"source": usp_id, "target": input_id, "label": "Harvest"})

        # Add analytical results ONLY for the root sample
        if is_root and sample.sample_type == 3:  # Only for PD samples
            analytical_results = []
            if sample.sec_result:
                analytical_results.append(("SEC", f"sec_{sample.sec_result.sample_id.sample_id}", {
                    "Main Peak": f"{sample.sec_result.main_peak}%" if sample.sec_result.main_peak else "N/A",
                    "HMW": f"{sample.sec_result.hmw}%" if sample.sec_result.hmw else "N/A",
                    "LMW": f"{sample.sec_result.lmw}%" if sample.sec_result.lmw else "N/A",
                    "QC Pass": "Yes" if sample.sec_result.qc_pass else "No"
                }))
            if sample.titer_result:
                analytical_results.append(("Titer", f"titer_{sample.titer_result.sample_id.sample_id}", {
                    "Titer": f"{sample.titer_result.titer} g/L" if sample.titer_result.titer else "N/A",
                    "QC Pass": "Yes" if sample.titer_result.qc_pass else "No"
                }))
            if sample.ce_sds_result:
                analytical_results.append(("CE-SDS", f"cesds_{sample.ce_sds_result.sample_id.sample_id}", {}))
            if sample.cief_result:
                analytical_results.append(("cIEF", f"cief_{sample.cief_result.sample_id.sample_id}", {}))
            if sample.mass_check_result:
                analytical_results.append(("Mass Check", f"mass_{sample.mass_check_result.sample_id.sample_id}", {
                    "Expected": f"{sample.mass_check_result.expected_mass} Da" if sample.mass_check_result.expected_mass else "N/A",
                    "Observed": f"{sample.mass_check_result.observed_mass} Da" if sample.mass_check_result.observed_mass else "N/A"
                }))
            if sample.glycan_result:
                analytical_results.append(("Glycan", f"glycan_{sample.glycan_result.sample_id.sample_id}", {}))
            if sample.hcp_result:
                analytical_results.append(("HCP", f"hcp_{sample.hcp_result.sample_id.sample_id}", {}))
            if sample.proa_result:
                analytical_results.append(("ProA", f"proa_{sample.proa_result.sample_id.sample_id}", {}))

            for assay_name, node_id, data in analytical_results:
                nodes.append({
                    "id": node_id,
                    "label": assay_name,
                    "type": "Analytical",
                    "data": data
                })
                edges.append({"source": f"pd_{sample.sample_id}", "target": node_id, "label": "Analyzed"})

    try:
        # Get the root PD sample
        pd_sample = get_pd_sample_by_id(sample_id)
        if not pd_sample:
            return {"nodes": [], "edges": []}

        # Start recursive tracing from root sample
        _trace_sample_recursive(pd_sample, is_root=True)

        return {"nodes": nodes, "edges": edges}

    except Exception as e:
        print(f"Error tracing lineage for {sample_id}: {e}")
        import traceback
        traceback.print_exc()
        return {"nodes": [], "edges": []}
