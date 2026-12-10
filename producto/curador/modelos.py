"""Contratos de datos (sección 8 de la especificación), con dataclasses para no depender de pydantic."""
from dataclasses import dataclass, field, asdict
from typing import Optional

MEDIA = ("modern_photo", "archival_photo", "drawing_or_engraving", "blueprint_or_plan", "physical_scale_model", "render_3d")
BANDAS = ("street", "elevated_oblique", "top_down")
REGIMENES = ("A_full_geospatial", "B_no_street_level", "C_archival_demolished")


@dataclass
class Edificio:
    name: str
    city: str
    wikidata_id: Optional[str] = None
    building_status: str = "extant"            # extant | demolished | ruins
    regime: str = "B_no_street_level"         # sin Mapillary, el régimen A no está disponible (sección 0)
    demolition_year: Optional[int] = None
    inception_year: Optional[int] = None
    target_epoch: Optional[list] = None        # [año0, año1]: estado objetivo (sección 12)
    centroid_lat: float = 0.0
    centroid_lon: float = 0.0
    radius_m: float = 30.0
    height_m: Optional[float] = None
    levels: Optional[int] = None
    footprint: Optional[list] = None           # [[lon, lat], ...]
    footprint_source: str = ""
    commons_category: Optional[str] = None
    p18: list = field(default_factory=list)            # imagen(es) oficial(es) de Wikidata: raíz de la verificación geométrica
    architect_qids: list = field(default_factory=list)
    architects: list = field(default_factory=list)
    archive_qids: list = field(default_factory=list)
    names: dict = field(default_factory=dict)  # idioma -> [nombres]
    languages: list = field(default_factory=list)
    country: str = ""
    streets_by_sector: dict = field(default_factory=dict)
    ambiguity_candidates: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


@dataclass
class Candidata:
    id: str
    source: str
    source_url: str                            # página de la imagen
    image_url: str
    thumb_url: Optional[str] = None
    license: str = ""
    author: str = ""
    data_provider: Optional[str] = None
    title: str = ""
    year: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    cam_lat: Optional[float] = None
    cam_lon: Optional[float] = None
    heading_deg: Optional[float] = None
    query: str = ""
    local_path: Optional[str] = None
    # filtros
    rejected: Optional[str] = None
    sharpness: Optional[float] = None
    phash: Optional[str] = None
    is_target: Optional[float] = None
    is_exterior: Optional[bool] = None
    media_type: Optional[str] = None
    elevation_band: Optional[str] = None
    shot_scale: Optional[str] = None
    quality_score: float = 0.5
    occlusion_score: float = 0.0
    azimuth_deg: Optional[float] = None        # del edificio a la cámara (0 = cámara al norte)
    azimuth_source: Optional[str] = None
    vpr_group: Optional[int] = None
    selected: bool = False
    auxiliary: bool = False

    def as_dict(self):
        return asdict(self)
