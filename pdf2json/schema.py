"""
Master schema for Vridhi valuation-report extraction.

This module is the single source of truth for the output shape. Every PDF, no
matter which agency template it uses, is normalized into ``ValuationReport``.
All fields are optional and default to ``None`` so the structure is identical
across documents -- a field that is absent in a given report is ``null``, never
missing.

The schema is a *union* of the fields seen across the sample templates
(Greenfinch, Black Olive, Saadhana). Template-specific blocks such as
``ndma_parameters`` are whole nested objects that are ``null`` when the source
template does not contain them.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class _Model(BaseModel):
    """Base: ignore unexpected keys so new-agency templates don't cause validation failures."""

    model_config = ConfigDict(extra="ignore")


# ── Report metadata / valuer ─────────────────────────────────────────────────
class Valuer(_Model):
    name: Optional[str] = None
    qualification: Optional[str] = None
    registration_id: Optional[str] = None
    address: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    head_office: Optional[str] = None
    branch_offices: Optional[str] = None
    company_name: Optional[str] = None
    company_type: Optional[str] = None
    govt_registered_valuer_no: Optional[str] = None
    chartered_engineer_no: Optional[str] = None
    institution_of_valuers_no: Optional[str] = None
    registered_valuer_income_tax_no: Optional[str] = None
    municipal_licensed_engineer_no: Optional[str] = None
    iov_membership_no: Optional[str] = None
    ibbi_registration_no: Optional[str] = None


class ReportMetadata(_Model):
    report_for: Optional[str] = None
    report_title: Optional[str] = None
    report_type: Optional[str] = None
    reference_no: Optional[str] = None
    bov_reference_no: Optional[str] = None
    report_tracking_no: Optional[str] = None
    valuer: Valuer = Valuer()


# ── Application details ───────────────────────────────────────────────────────
class ApplicationDetails(_Model):
    file_lan_system_no: Optional[str] = None
    date_of_initiate: Optional[str] = None
    date_of_visit: Optional[str] = None
    date_of_report: Optional[str] = None
    name_of_applicant: Optional[str] = None
    contact_person_name_and_no: Optional[str] = None
    loan_type: Optional[str] = None
    person_met_at_site_and_relationship: Optional[str] = None
    name_of_property_owner: Optional[str] = None
    name_of_property_owner_as_per_legal_document: Optional[str] = None
    property_category: Optional[str] = None
    documents_provided: Optional[List[str]] = None


# ── Location ──────────────────────────────────────────────────────────────────
class LocationDetails(_Model):
    postal_address: Optional[str] = None
    locality_name: Optional[str] = None
    district: Optional[str] = None
    taluk: Optional[str] = None
    landmark_nearby: Optional[str] = None
    distance_from_branch: Optional[str] = None
    lat_long: Optional[str] = None
    latitude: Optional[str] = None
    longitude: Optional[str] = None
    legal_address: Optional[str] = None
    address_of_property_as_per_doc: Optional[str] = None
    pid_no: Optional[str] = None
    local_municipal_body_type: Optional[str] = None


# ── Property overview (select-by-bold fields) ─────────────────────────────────
class PropertyOverview(_Model):
    address_matching: Optional[str] = None
    jurisdiction: Optional[str] = None
    property_holding_type: Optional[str] = None
    marketability: Optional[str] = None
    type_of_property: Optional[str] = None
    occupancy_status: Optional[str] = None


# ── Schedule of property ──────────────────────────────────────────────────────
class Directions(_Model):
    north: Optional[str] = None
    east: Optional[str] = None
    west: Optional[str] = None
    south: Optional[str] = None


class ScheduleOfProperty(_Model):
    as_per_legal_documents: Directions = Directions()
    as_per_site_visit: Directions = Directions()
    as_per_vao: Optional[Directions] = None


# ── NDMA parameters (whole block null when template lacks it) ─────────────────
class NdmaParameters(_Model):
    # Structural-parameter format (older templates — sample2)
    nature_of_building_wing: Optional[str] = None
    plan_aspect_ratio: Optional[str] = None
    structure_type: Optional[str] = None
    projected_parts_available: Optional[str] = None
    type_of_masonry: Optional[str] = None
    expansion_joint_available: Optional[str] = None
    roof_type: Optional[str] = None
    steel_grade: Optional[str] = None
    mortar_type: Optional[str] = None
    concrete_grade: Optional[str] = None
    environment_exposure_condition: Optional[str] = None
    footing_type: Optional[str] = None
    seismic_zone: Optional[str] = None
    soil_liquefiable: Optional[str] = None
    coastal_regulatory_zone: Optional[str] = None
    soil_slope_vulnerable_to_landslide: Optional[str] = None
    flood_prone_area: Optional[str] = None
    ground_slope_more_than_20: Optional[str] = None
    fire_exit: Optional[str] = None
    # Zone-checklist format (newer templates — VID271538122239, VID867800529522, etc.)
    flood_zone: Optional[str] = None
    cyclone_zone: Optional[str] = None
    landslide_prone_zone: Optional[str] = None
    cr_zone: Optional[str] = None
    demolition_zone_risk: Optional[str] = None
    demolition_risk_details: Optional[str] = None
    property_follows_ndma_guidelines: Optional[str] = None


# ── Approved plan / technical ─────────────────────────────────────────────────
class ApprovedPlanDetails(_Model):
    sanction_plan_provided: Optional[str] = None
    layout_plan_details: Optional[str] = None
    construction_plan_details: Optional[str] = None
    date_of_sanction: Optional[str] = None
    plan_validity: Optional[str] = None
    approving_authority: Optional[str] = None
    approved_usage: Optional[str] = None
    number_of_floors_in_building: Optional[str] = None


class TechnicalDetails(_Model):
    construction_quality: Optional[str] = None
    sanctioned_floors: Optional[str] = None
    actual_floors: Optional[str] = None
    construction_type: Optional[str] = None
    lift_available: Optional[str] = None
    no_of_lifts: Optional[str] = None


class AccommodationRow(_Model):
    floor: Optional[str] = None
    no_of_rooms: Optional[str] = None
    no_of_kitchen: Optional[str] = None
    no_of_bathrooms: Optional[str] = None
    sanctioned_usage: Optional[str] = None
    actual_usage_and_remarks: Optional[str] = None
    occupancy_details: Optional[str] = None


class CompletionStatus(_Model):
    percent_completed: Optional[str] = None
    percent_recommended: Optional[str] = None


class PropertyAge(_Model):
    current_age: Optional[str] = None
    residual_age: Optional[str] = None


# ── Plot area / area details ──────────────────────────────────────────────────
class PlotAreaMeasure(_Model):
    east_to_west: Optional[str] = None
    east_to_west_northern_side: Optional[str] = None
    east_to_west_southern_side: Optional[str] = None
    north_to_south: Optional[str] = None
    north_to_south_eastern_side: Optional[str] = None
    north_to_south_western_side: Optional[str] = None
    east: Optional[str] = None
    west: Optional[str] = None
    north: Optional[str] = None
    south: Optional[str] = None
    area: Optional[str] = None
    area_sqyds: Optional[str] = None
    area_sqm: Optional[str] = None
    area_cents: Optional[str] = None


class PlotAreaDetails(_Model):
    as_per_documents: PlotAreaMeasure = PlotAreaMeasure()
    as_per_plan: PlotAreaMeasure = PlotAreaMeasure()
    as_per_site_visit: PlotAreaMeasure = PlotAreaMeasure()


class AreaDetailRow(_Model):
    floor: Optional[str] = None
    permissible_area: Optional[str] = None
    plan_bua: Optional[str] = None
    actual_area: Optional[str] = None
    carpet_area: Optional[str] = None


# ── Valuation ─────────────────────────────────────────────────────────────────
class ValuationLineItem(_Model):
    area: Optional[str] = None
    rate: Optional[str] = None
    total_value: Optional[str] = None


class ValuationLineItems(_Model):
    land: ValuationLineItem = ValuationLineItem()
    bua: ValuationLineItem = ValuationLineItem()
    bua_existing: ValuationLineItem = ValuationLineItem()
    bua_proposed: ValuationLineItem = ValuationLineItem()
    bua_renovation: ValuationLineItem = ValuationLineItem()
    finishing: ValuationLineItem = ValuationLineItem()
    depreciation: ValuationLineItem = ValuationLineItem()
    car_parking: ValuationLineItem = ValuationLineItem()
    amenities_other_charges: ValuationLineItem = ValuationLineItem()


class GovernmentValue(_Model):
    rate_per_sqft: Optional[str] = None
    rate_per_sqm: Optional[str] = None
    total_value: Optional[str] = None


class Valuation(_Model):
    line_items: ValuationLineItems = ValuationLineItems()
    approved_cost_of_construction_as_per_norms: Optional[str] = None
    cost_of_construction: Optional[str] = None
    proposed_cost_of_construction: Optional[str] = None
    realizable_value: Optional[str] = None
    realizable_value_on_date: Optional[str] = None
    property_value_as_on_date: Optional[str] = None
    property_value_on_post_completion: Optional[str] = None
    fair_market_value: Optional[str] = None
    distress_value: Optional[str] = None
    land_market_rate_range_min: Optional[str] = None
    land_market_rate_range_max: Optional[str] = None
    government_value: GovernmentValue = GovernmentValue()


class MaterialAtSiteRow(_Model):
    description: Optional[str] = None
    rs_per_sqft: Optional[str] = None
    qty: Optional[str] = None
    total_value: Optional[str] = None


class EstimationAndMaterialAtSite(_Model):
    estimation_cost_provided_by_customer: Optional[str] = None
    estimation_cost_status: Optional[str] = None
    extra_cost_for_internal_amenities: Optional[str] = None
    material_at_site: Optional[List[MaterialAtSiteRow]] = None
    value_of_extra_amenities: Optional[str] = None


class StageOfConstructionRow(_Model):
    description_of_structure: Optional[str] = None
    description_of_stage: Optional[str] = None
    percent_completed: Optional[str] = None
    percent_recommended: Optional[str] = None
    final_recommendations: Optional[str] = None


class AdditionalChecks(_Model):
    approach_road_to_property: Optional[str] = None
    development_of_surrounding_areas: Optional[str] = None
    distance_from_branch: Optional[str] = None
    distance_from_city_center: Optional[str] = None
    distance_from_corporation_limits_or_bus_stop: Optional[str] = None
    electricity: Optional[str] = None
    electricity_distributor: Optional[str] = None
    electricity_meter_no_at_site: Optional[str] = None
    water_supply: Optional[str] = None
    water_distributor: Optional[str] = None
    sewer_provision: Optional[str] = None
    sewer_line_connected_to_main_sewer: Optional[str] = None
    electricity_meter_at_site: Optional[str] = None
    any_demolition_threat: Optional[str] = None


class ReportClosing(_Model):
    date: Optional[str] = None
    place: Optional[str] = None
    person_visited: Optional[str] = None
    person_visited_and_designation: Optional[str] = None
    person_visited_employee_code: Optional[str] = None
    report_done_by: Optional[str] = None
    signed_by: Optional[str] = None
    signing_authority_name: Optional[str] = None
    signing_authority_designation: Optional[str] = None
    signing_authority_employee_code: Optional[str] = None
    signature_date: Optional[str] = None
    approved_by_name: Optional[str] = None
    approved_by_designation: Optional[str] = None
    approved_by_employee_code: Optional[str] = None


# ── Root ──────────────────────────────────────────────────────────────────────
class ValuationReport(_Model):
    report_metadata: ReportMetadata = ReportMetadata()
    application_details: ApplicationDetails = ApplicationDetails()
    location_details: LocationDetails = LocationDetails()
    property_overview: PropertyOverview = PropertyOverview()
    schedule_of_property: ScheduleOfProperty = ScheduleOfProperty()
    boundaries_matching: Optional[str] = None
    property_identified: Optional[str] = None
    approach_road_size: Optional[str] = None
    pictures_in_e_khata_matching: Optional[str] = None
    clarification_if_not_matching: Optional[str] = None
    ndma_parameters: Optional[NdmaParameters] = None
    approved_plan_details: ApprovedPlanDetails = ApprovedPlanDetails()
    technical_details: TechnicalDetails = TechnicalDetails()
    accommodation_details: Optional[List[AccommodationRow]] = None
    completion_status: CompletionStatus = CompletionStatus()
    property_age: PropertyAge = PropertyAge()
    plot_area_details: PlotAreaDetails = PlotAreaDetails()
    area_details: Optional[List[AreaDetailRow]] = None
    valuation: Valuation = Valuation()
    estimation_and_material_at_site: EstimationAndMaterialAtSite = EstimationAndMaterialAtSite()
    stage_of_construction: Optional[List[StageOfConstructionRow]] = None
    additional_checks: AdditionalChecks = AdditionalChecks()
    remarks: Optional[List[str]] = None
    notes: Optional[List[str]] = None
    concerns: Optional[List[str]] = None
    declaration: Optional[List[str]] = None
    report_closing: ReportClosing = ReportClosing()
    additional_data: Optional[Dict[str, Any]] = None


def empty_template() -> dict:
    """Return the fully-null master template as a plain dict.

    Nested objects are expanded to their full key set with ``None`` leaves;
    list-valued sections stay ``None``. This is the skeleton that LLM output is
    merged onto so every result has an identical structure.
    """
    return ValuationReport().model_dump()


# Convenience constant for callers that just want the skeleton.
EMPTY_TEMPLATE = empty_template()
