"""
Template Manager - Utilities for managing analysis templates

This module provides utilities for creating, loading, and managing
analysis templates (saved configurations).
"""

from typing import Dict, Any, List, Optional, Tuple
from django.db import transaction


class AnalysisTemplateManager:
    """
    Manages loading, saving, and applying analysis templates.

    Templates are saved configurations that can be reused across
    different experiments. Users can create custom templates or
    use predefined ones.

    Usage:
        # Save current configuration as template
        template = AnalysisTemplateManager.save_template(
            template_name='My Asymmetric v1',
            analysis_type='ASYMMETRIC',
            parameters={'proa_start': 420, ...},
            created_by='user@example.com'
        )

        # Load template
        template = AnalysisTemplateManager.load_template('My Asymmetric v1')

        # Get all templates for a type
        templates = AnalysisTemplateManager.get_templates_by_type('ASYMMETRIC')
    """

    @staticmethod
    def save_template(template_name: str, analysis_type: str,
                     parameters: Dict[str, Any], description: str = "",
                     created_by: str = "", is_default: bool = False):
        """
        Create or update an analysis template.

        Args:
            template_name: Name for the template (must be unique)
            analysis_type: Analysis type key (e.g., 'ASYMMETRIC')
            parameters: Dictionary of analysis parameters
            description: Optional description
            created_by: Username of creator
            is_default: Whether this should be the default template for this type

        Returns:
            OctetAnalysisTemplate instance

        Raises:
            ValueError: If analysis_type is invalid
        """
        from plotly_integration.models import OctetAnalysisTemplate
        from .analysis_manager import AnalysisManager

        # Validate analysis type exists
        if not AnalysisManager.is_registered(analysis_type):
            available = ', '.join(AnalysisManager.list_registered_types())
            raise ValueError(
                f"Invalid analysis_type: '{analysis_type}'. "
                f"Available types: {available}"
            )

        # If setting as default, unset other defaults for this type
        if is_default:
            OctetAnalysisTemplate.objects.filter(
                analysis_type=analysis_type,
                is_default=True
            ).update(is_default=False)

        # Create or update template
        template, created = OctetAnalysisTemplate.objects.update_or_create(
            template_name=template_name,
            defaults={
                'analysis_type': analysis_type,
                'parameters': parameters,
                'description': description,
                'created_by': created_by,
                'is_default': is_default
            }
        )

        action = "created" if created else "updated"
        print(f"✅ Template '{template_name}' {action} for {analysis_type}")

        return template

    @staticmethod
    def load_template(template_name: str):
        """
        Load a template by name.

        Args:
            template_name: Name of template to load

        Returns:
            OctetAnalysisTemplate instance, or None if not found
        """
        from plotly_integration.models import OctetAnalysisTemplate

        try:
            return OctetAnalysisTemplate.objects.get(template_name=template_name)
        except OctetAnalysisTemplate.DoesNotExist:
            return None

    @staticmethod
    def load_template_by_id(template_id: int):
        """
        Load a template by ID.

        Args:
            template_id: Template ID

        Returns:
            OctetAnalysisTemplate instance, or None if not found
        """
        from plotly_integration.models import OctetAnalysisTemplate

        try:
            return OctetAnalysisTemplate.objects.get(id=template_id)
        except OctetAnalysisTemplate.DoesNotExist:
            return None

    @staticmethod
    def get_templates_by_type(analysis_type: str) -> List:
        """
        Get all templates for a specific analysis type.

        Args:
            analysis_type: Analysis type key

        Returns:
            List of OctetAnalysisTemplate instances
        """
        from plotly_integration.models import OctetAnalysisTemplate

        return list(
            OctetAnalysisTemplate.objects.filter(analysis_type=analysis_type)
            .order_by('-is_default', 'template_name')
        )

    @staticmethod
    def get_all_templates() -> List:
        """
        Get all templates, grouped by analysis type.

        Returns:
            List of OctetAnalysisTemplate instances ordered by type and name
        """
        from plotly_integration.models import OctetAnalysisTemplate

        return list(
            OctetAnalysisTemplate.objects.all()
            .order_by('analysis_type', '-is_default', 'template_name')
        )

    @staticmethod
    def get_default_template(analysis_type: str):
        """
        Get the default template for an analysis type.

        Args:
            analysis_type: Analysis type key

        Returns:
            OctetAnalysisTemplate instance, or None if no default set
        """
        from plotly_integration.models import OctetAnalysisTemplate

        return OctetAnalysisTemplate.objects.filter(
            analysis_type=analysis_type,
            is_default=True
        ).first()

    @staticmethod
    def set_default_template(template_name: str) -> bool:
        """
        Set a template as the default for its analysis type.

        Args:
            template_name: Name of template to set as default

        Returns:
            True if successful, False if template not found
        """
        from plotly_integration.models import OctetAnalysisTemplate

        template = AnalysisTemplateManager.load_template(template_name)

        if not template:
            return False

        # Unset other defaults for this type
        with transaction.atomic():
            OctetAnalysisTemplate.objects.filter(
                analysis_type=template.analysis_type,
                is_default=True
            ).update(is_default=False)

            # Set this one as default
            template.is_default = True
            template.save()

        return True

    @staticmethod
    def delete_template(template_name: str) -> bool:
        """
        Delete a template.

        Args:
            template_name: Name of template to delete

        Returns:
            True if deleted, False if not found
        """
        from plotly_integration.models import OctetAnalysisTemplate

        try:
            template = OctetAnalysisTemplate.objects.get(template_name=template_name)
            template.delete()
            print(f"✅ Template '{template_name}' deleted")
            return True
        except OctetAnalysisTemplate.DoesNotExist:
            return False

    @staticmethod
    def duplicate_template(source_template_name: str, new_template_name: str,
                          created_by: str = "") -> Optional:
        """
        Create a copy of an existing template.

        Args:
            source_template_name: Name of template to copy
            new_template_name: Name for the new template
            created_by: Username of creator

        Returns:
            New OctetAnalysisTemplate instance, or None if source not found
        """
        source = AnalysisTemplateManager.load_template(source_template_name)

        if not source:
            return None

        return AnalysisTemplateManager.save_template(
            template_name=new_template_name,
            analysis_type=source.analysis_type,
            parameters=source.parameters.copy(),  # Deep copy parameters
            description=f"Copy of {source_template_name}",
            created_by=created_by,
            is_default=False  # Copies are never default
        )

    @staticmethod
    def get_template_choices_for_dropdown(analysis_type: str = None) -> List[Dict]:
        """
        Get template choices formatted for Dash dropdown.

        Args:
            analysis_type: Optional filter by analysis type

        Returns:
            List of {label, value} dicts for dropdown options
        """
        if analysis_type:
            templates = AnalysisTemplateManager.get_templates_by_type(analysis_type)
        else:
            templates = AnalysisTemplateManager.get_all_templates()

        choices = []
        for template in templates:
            label = template.template_name
            if template.is_default:
                label += " (Default)"

            choices.append({
                'label': label,
                'value': template.id  # Use ID for value to handle name changes
            })

        return choices

    @staticmethod
    def export_template_to_json(template_name: str) -> Optional[Dict]:
        """
        Export a template as JSON (for sharing/backup).

        Args:
            template_name: Name of template to export

        Returns:
            Dictionary with template data, or None if not found
        """
        template = AnalysisTemplateManager.load_template(template_name)

        if not template:
            return None

        return {
            'template_name': template.template_name,
            'analysis_type': template.analysis_type,
            'description': template.description,
            'parameters': template.parameters,
            'created_by': template.created_by,
            'created_date': template.created_date.isoformat(),
            'modified_date': template.modified_date.isoformat()
        }

    @staticmethod
    def import_template_from_json(template_data: Dict, imported_by: str = "") -> Optional:
        """
        Import a template from JSON data.

        Args:
            template_data: Dictionary with template data (from export_template_to_json)
            imported_by: Username of importer

        Returns:
            Created OctetAnalysisTemplate instance
        """
        return AnalysisTemplateManager.save_template(
            template_name=template_data['template_name'],
            analysis_type=template_data['analysis_type'],
            parameters=template_data['parameters'],
            description=template_data.get('description', ''),
            created_by=imported_by or template_data.get('created_by', ''),
            is_default=False
        )

    @staticmethod
    def validate_template_parameters(template, analyzer_class) -> Tuple[bool, List[str]]:
        """
        Validate that template parameters match the analyzer's schema.

        Args:
            template: OctetAnalysisTemplate instance
            analyzer_class: Analyzer class to validate against

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        try:
            # Get expected parameters from analyzer
            temp_analyzer = analyzer_class(experiment=None)
            expected_params = temp_analyzer.get_default_parameters().keys()
            template_params = template.parameters.keys()

            # Check for missing parameters
            missing = set(expected_params) - set(template_params)
            if missing:
                errors.append(f"Missing parameters: {', '.join(missing)}")

            # Check for unexpected parameters
            unexpected = set(template_params) - set(expected_params)
            if unexpected:
                errors.append(f"Unexpected parameters: {', '.join(unexpected)}")

        except Exception as e:
            errors.append(f"Validation error: {str(e)}")

        return len(errors) == 0, errors
