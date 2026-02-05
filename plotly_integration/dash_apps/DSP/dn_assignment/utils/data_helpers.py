"""Database query helpers for DN Assignment app."""
from typing import List, Optional
from difflib import get_close_matches
from django.contrib.auth.models import User
from plotly_integration.models import LimsDnAssignment, LimsSampleAnalysis
import pandas as pd


def fuzzy_match_username(input_name: str) -> Optional[str]:
    """
    Use fuzzy matching to find closest username.

    Args:
        input_name: The username input to match

    Returns:
        Closest matching username or None
    """
    all_usernames = list(User.objects.values_list("username", flat=True))
    matches = get_close_matches(input_name.strip(), all_usernames, n=1, cutoff=0.6)
    return matches[0] if matches else None


def normalize_project_id(project_id: str) -> str:
    """
    Normalize project ID for consistent filtering.

    Examples:
        SI-49T5 -> si-49t5
        si-49t5 -> si-49t5
        49t5 -> si-49t5

    Args:
        project_id: Raw project ID string

    Returns:
        Normalized project ID
    """
    if not project_id:
        return ""

    # Convert to lowercase
    normalized = project_id.lower().strip()

    # If it doesn't start with "si-" but looks like a project code, add it
    if normalized and not normalized.startswith("si-") and len(normalized) <= 10:
        # Check if it looks like a project code (alphanumeric with possible dash)
        if any(c.isalpha() for c in normalized) and any(c.isdigit() for c in normalized):
            normalized = f"si-{normalized}"

    return normalized


def get_all_dn_assignments() -> List[dict]:
    """
    Get all DN assignments with related data for table display.
    Optimized to limit results to most recent experiments.

    Returns:
        List of DN assignment dictionaries
    """
    # Only fetch the most recent 500 DNs to improve performance
    # Most users won't need to see thousands of old experiments
    # Users can filter by project/status to narrow down further
    assignments = LimsDnAssignment.objects.select_related(
        "input_pd_sample",
        "output_pd_sample"
    ).order_by('-dn')[:500]

    df = pd.DataFrame([{
        "dn": a.dn,
        "project_id": a.project_id,
        "unit_operation": a.unit_operation,
        "scouting_details": a.scouting_details,
        "created_by": a.created_by.username if a.created_by else "",
        "assigned_to": a.assigned_to.username if a.assigned_to else "",
        "notes": a.notes,
        "status": a.status,
        "input_pd": a.input_pd_sample.sample_id if a.input_pd_sample else "",
        "output_pd": a.output_pd_sample.sample_id if a.output_pd_sample else "",
        "date_created": a.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "date_updated": a.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
        "link": f'[📊 View](/plotly_integration/dash-app/app/AktaChromatogramApp/?dn={a.dn})',
        # Mass balance fields
        "input_volume": a.input_volume,
        "input_concentration": a.input_concentration,
        "output_volume": a.output_volume,
        "output_concentration": a.output_concentration
    } for a in assignments])

    if df.empty:
        return []

    # Sort by DN number (descending)
    try:
        df["dn_numeric"] = pd.to_numeric(df["dn"], errors="coerce")
        df = df.sort_values(by="dn_numeric", ascending=False).drop(columns="dn_numeric")
    except Exception:
        df = df.sort_values(by="dn", ascending=False)

    return df.to_dict("records")


def get_dn_table_style_conditional() -> List[dict]:
    """
    Get conditional styling for DN table.

    Returns:
        List of conditional style rules
    """
    return [
        {
            "if": {"filter_query": '{status} = "Completed"', "column_id": "dn"},
            "backgroundColor": "#d4edda",
            "color": "#155724"
        },
        {
            "if": {"filter_query": '{status} = "Pending"', "column_id": "dn"},
            "backgroundColor": "#fff3cd",
            "color": "#856404"
        }
    ]


def get_next_dn_number() -> int:
    """
    Get the next available DN number.

    Returns:
        Next DN number
    """
    last = LimsDnAssignment.objects.order_by("-dn").first()
    if last and isinstance(last.dn, int):
        return last.dn
    elif last and last.dn.isdigit():
        return int(last.dn)
    return 0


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
        "dn": s.dn.dn if s.dn else "",
        "description": s.description or "",
        "sample_date": s.sample_date.strftime("%Y-%m-%d") if s.sample_date else "",
        "a280": s.a280_result if s.a280_result else "",
        "analyst": s.analyst or "",
        "notes": s.notes or "",
        "status": s.status or "in_progress"
    } for s in samples])

    if df.empty:
        return []

    # Sort by sample_id descending
    df = df.sort_values(by="sample_id", ascending=False)
    return df.to_dict("records")


def get_pd_table_style_conditional() -> List[dict]:
    """
    Get conditional styling for PD sample table.

    Returns:
        List of conditional style rules
    """
    return [
        {
            "if": {"filter_query": '{status} = "complete"', "column_id": "sample_id"},
            "backgroundColor": "#d4edda",
            "color": "#155724"
        },
        {
            "if": {"filter_query": '{status} = "in_progress"', "column_id": "sample_id"},
            "backgroundColor": "#fff3cd",
            "color": "#856404"
        },
        {
            "if": {"filter_query": '{status} = "review"', "column_id": "sample_id"},
            "backgroundColor": "#d1ecf1",
            "color": "#0c5460"
        },
    ]


def get_dn_lineage(dn_number: int) -> dict:
    """
    Get the full lineage for a DN experiment, showing both inputs and outputs.

    Args:
        dn_number: DN experiment number to trace

    Returns:
        Dictionary containing nodes and edges for flowchart visualization
    """
    from plotly_integration.models import LimsSourceMaterial, LimsUpstreamSamples

    nodes = []
    edges = []
    visited_samples = set()
    visited_dns = set()

    def _add_sample_node(sample: LimsSampleAnalysis, node_id: str):
        """Helper to add a sample node."""
        if any(n["id"] == node_id for n in nodes):
            return

        sample_type_map = {3: "PD", 1: "UP", 2: "FB"}
        sample_node_type = sample_type_map.get(sample.sample_type, "Other")

        nodes.append({
            "id": node_id,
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

    def _trace_input_sample_backward(sample: LimsSampleAnalysis, parent_sm_id: str, input_index: int):
        """Trace an input sample backwards through its history."""
        if sample.sample_id in visited_samples:
            return
        visited_samples.add(sample.sample_id)

        # Determine node ID based on sample type
        if sample.sample_type == 3:  # PD
            sample_id = f"pd_{sample.sample_id}"
        else:  # UP/FB
            sample_id = f"input_{sample.sample_id}"

        # Add the sample node
        _add_sample_node(sample, sample_id)

        # Connect to parent SM
        edges.append({"source": sample_id, "target": parent_sm_id, "label": f"Input {input_index}"})

        # If it's a PD sample, trace it back through its DN
        if sample.sample_type == 3 and sample.dn and sample.dn.dn not in visited_dns:
            visited_dns.add(sample.dn.dn)
            dn = sample.dn
            dn_id = f"dn_{dn.dn}"

            # Add DN node
            if not any(n["id"] == dn_id for n in nodes):
                nodes.append({
                    "id": dn_id,
                    "label": f"DN{dn.dn}",
                    "type": "DN",
                    "data": {
                        "Project": dn.project_id or "",
                        "Unit Operation": dn.unit_operation or "",
                        "Created By": dn.created_by.username if dn.created_by else "",
                        "Status": dn.status or ""
                    }
                })

            # Connect DN to PD
            edges.append({"source": dn_id, "target": sample_id, "label": "Processed"})

            # Trace DN's source material
            if dn.source_material:
                sm = dn.source_material
                sm_id = f"sm_{sm.sm_id}"

                if not any(n["id"] == sm_id for n in nodes):
                    nodes.append({
                        "id": sm_id,
                        "label": f"SM{sm.sm_id}",
                        "type": "SM",
                        "data": {
                            "Name": sm.name or "",
                            "Project": sm.project_id or "",
                            "Volume": f"{sm.source_volume} mL" if sm.source_volume else "N/A",
                            "Concentration": f"{sm.final_concentration} mg/mL" if sm.final_concentration else "N/A"
                        }
                    })

                # Connect SM to DN
                edges.append({"source": sm_id, "target": dn_id, "label": "Input Material"})

                # Trace SM's inputs recursively
                for idx, inp_sample in enumerate(sm.samples.all(), 1):
                    _trace_input_sample_backward(inp_sample, sm_id, idx)

        # If it's UP/FB, trace to bioreactor
        elif sample.sample_type in [1, 2] and sample.up:
            up_sample = sample.up
            usp_id = f"usp_{sample.sample_id}"

            if not any(n["id"] == usp_id for n in nodes):
                nodes.append({
                    "id": usp_id,
                    "label": "Bioreactor",
                    "type": "USP",
                    "data": {
                        "Sample": sample.sample_id,
                        "Vessel": up_sample.vessel_type or "",
                        "Project": up_sample.project or "",
                        "Cell Line": up_sample.cell_line or "",
                        "Harvest Date": up_sample.harvest_date.strftime("%Y-%m-%d") if up_sample.harvest_date else ""
                    }
                })

            edges.append({"source": usp_id, "target": sample_id, "label": "Harvest"})

    try:
        # Get the DN experiment
        dn = LimsDnAssignment.objects.select_related("source_material").get(dn=dn_number)
        visited_dns.add(dn.dn)

        # Add central DN node
        dn_id = f"dn_{dn.dn}"
        nodes.append({
            "id": dn_id,
            "label": f"DN{dn.dn}",
            "type": "DN",
            "data": {
                "Project": dn.project_id or "",
                "Unit Operation": dn.unit_operation or "",
                "Created By": dn.created_by.username if dn.created_by else "",
                "Assigned To": dn.assigned_to.username if dn.assigned_to else "",
                "Status": dn.status or "",
                "Notes": dn.notes or ""
            }
        })

        # Trace backwards to source material and inputs
        if dn.source_material:
            sm = dn.source_material
            sm_id = f"sm_{sm.sm_id}"

            nodes.append({
                "id": sm_id,
                "label": f"SM{sm.sm_id}",
                "type": "SM",
                "data": {
                    "Name": sm.name or "",
                    "Project": sm.project_id or "",
                    "Volume": f"{sm.source_volume} mL" if sm.source_volume else "N/A",
                    "Concentration": f"{sm.final_concentration} mg/mL" if sm.final_concentration else "N/A",
                    "pH": str(sm.final_pH) if sm.final_pH else "N/A"
                }
            })

            edges.append({"source": sm_id, "target": dn_id, "label": "Input Material"})

            # Trace all input samples recursively
            for idx, input_sample in enumerate(sm.samples.all(), 1):
                _trace_input_sample_backward(input_sample, sm_id, idx)

        # Trace forward to output PD samples
        output_samples = LimsSampleAnalysis.objects.filter(dn=dn, sample_type=3)
        for pd_sample in output_samples:
            pd_id = f"pd_{pd_sample.sample_id}"

            _add_sample_node(pd_sample, pd_id)
            edges.append({"source": dn_id, "target": pd_id, "label": "Output"})

        return {"nodes": nodes, "edges": edges}

    except LimsDnAssignment.DoesNotExist:
        return {"nodes": [], "edges": []}
    except Exception as e:
        print(f"Error tracing DN lineage for DN{dn_number}: {e}")
        import traceback
        traceback.print_exc()
        return {"nodes": [], "edges": []}

def get_samples_for_dn(dn_number: int, sample_type: Optional[int] = None) -> List[LimsSampleAnalysis]:
    """
    Get samples linked to a specific DN.

    Args:
        dn_number: DN number to query
        sample_type: Optional sample type filter

    Returns:
        List of LimsSampleAnalysis objects
    """
    dn_obj = LimsDnAssignment.objects.filter(dn=dn_number).first()
    if not dn_obj:
        return []

    query = LimsSampleAnalysis.objects.filter(dn=dn_obj)
    if sample_type is not None:
        query = query.filter(sample_type=sample_type)

    return list(query.order_by("sample_id"))


def get_user_options() -> List[dict]:
    """
    Get all usernames for dropdown options.

    Returns:
        List of user option dictionaries
    """
    users = User.objects.all().values_list("username", flat=True)
    return [{"label": u, "value": u} for u in users]


def get_pd_sample_data(pd_id: str) -> Optional[dict]:
    """
    Get PD sample data for auto-population of volume and concentration.

    Args:
        pd_id: PD sample ID (e.g., "PD123")

    Returns:
        Dictionary with volume and concentration data, or None if not found
    """
    try:
        sample = LimsSampleAnalysis.objects.get(sample_id=pd_id, sample_type=3)
        return {
            "sample_id": sample.sample_id,
            "description": sample.description or "",
            "a280": sample.a280_result,  # This is the concentration
            "volume": None,  # PD samples don't typically store volume - will need manual entry
            "sample_date": sample.sample_date.strftime("%Y-%m-%d") if sample.sample_date else ""
        }
    except LimsSampleAnalysis.DoesNotExist:
        return None


def get_all_pd_samples_for_dropdown() -> List[dict]:
    """
    Get all PD samples for dropdown options.

    Returns:
        List of dictionaries with label and value for dropdowns
    """
    samples = LimsSampleAnalysis.objects.filter(sample_type=3).order_by("-sample_id")[:200]  # Limit to recent 200
    return [{
        "label": f"{s.sample_id} - {s.description or 'No description'} ({s.sample_date.strftime('%Y-%m-%d') if s.sample_date else 'No date'})",
        "value": s.sample_id
    } for s in samples]


def get_dn_samples_and_results(dn_number: int) -> dict:
    """
    Get all samples and analytical results for a DN experiment.

    Args:
        dn_number: DN experiment number

    Returns:
        Dictionary with 'samples' and 'source_materials' keys
    """
    from plotly_integration.models import (
        LimsDnAssignment, LimsSampleAnalysis, LimsSourceMaterial,
        LimsSecResult, LimsCiefResult, LimsCeSdsResult
    )

    try:
        dn = LimsDnAssignment.objects.select_related("source_material").get(dn=dn_number)
    except LimsDnAssignment.DoesNotExist:
        return {"samples": [], "source_materials": []}

    # Get output samples (PD samples linked to this DN)
    output_samples = LimsSampleAnalysis.objects.filter(dn=dn, sample_type=3).order_by("sample_id")

    samples_data = []
    for sample in output_samples:
        # Get analytical results
        sec_results = LimsSecResult.objects.filter(sample_id=sample.sample_id).values(
            "main_peak", "hmw", "lmw"
        )
        cief_results = LimsCiefResult.objects.filter(sample_id=sample.sample_id).values(
            "main_peak"
        )
        cesds_results = LimsCeSdsResult.objects.filter(sample_id=sample.sample_id).values(
            "purity"
        )

        samples_data.append({
            "sample_id": sample.sample_id,
            "description": sample.description or "",
            "sample_date": sample.sample_date.strftime("%Y-%m-%d") if sample.sample_date else "",
            "a280": sample.a280_result,
            "analyst": sample.analyst or "",
            "status": sample.status or "in_progress",
            "notes": sample.notes or "",
            "sec_results": [{
                "monomer": r["main_peak"],
                "hmw": r["hmw"],
                "lmw": r["lmw"],
                "method": "N/A"
            } for r in sec_results],
            "cief_results": [{
                "main_peak": r["main_peak"],
                "pi": "N/A",
                "method": "N/A"
            } for r in cief_results],
            "cesds_results": [{
                "purity": r["purity"],
                "method": "N/A"
            } for r in cesds_results]
        })

    # Get source material info
    source_materials_data = []
    if dn.source_material:
        sm = dn.source_material

        # Get input samples used in this source material
        input_samples = sm.samples.all()
        input_samples_data = [{
            "sample_id": inp.sample_id,
            "sample_type": "PD" if inp.sample_type == 3 else ("UP" if inp.sample_type == 1 else "FB"),
            "description": inp.description or ""
        } for inp in input_samples]

        source_materials_data.append({
            "sm_id": sm.sm_id,
            "name": sm.name or "",
            "project_id": sm.project_id or "",
            "volume": sm.final_total_volume,
            "concentration": sm.final_concentration,
            "pH": sm.final_pH,
            "conductivity": sm.final_conductivity,
            "input_samples": input_samples_data
        })

    return {
        "samples": samples_data,
        "source_materials": source_materials_data
    }
