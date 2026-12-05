"""
Kerala Locality Coordinate Matrix, Haversine Distance Engine,
and OpenStreetMap Nominatim Geocoding for Local Hire.
Covers all 14 districts of Kerala with major towns, municipalities, and localities.
"""

import math
import threading
import time
from typing import Any, Dict, List, Optional, Tuple
import requests

# Earth's mean radius in kilometers
EARTH_RADIUS_KM = 6371.0

# Reasonable geographical bounding box for Kerala (with small border margin)
KERALA_MIN_LAT = 7.9
KERALA_MAX_LAT = 13.0
KERALA_MIN_LON = 74.5
KERALA_MAX_LON = 77.8

ACCURACY_LEVELS = ("exact", "address", "approximate")

# OpenStreetMap Nominatim policy-compliant User-Agent
OSM_USER_AGENT = "LocalHireDesktopApp/2.0 (Kerala Micro-Jobs; localhire-desktop)"
NOMINATIM_SEARCH_URL = "https://nominatim.openstreetmap.org/search"

_NOMINATIM_LOCK = threading.Lock()
_LAST_NOMINATIM_TS = 0.0

# Predefined coordinate reference matrix covering all 14 Kerala districts
LOCALITY_DATA: Dict[str, Tuple[float, float]] = {
    # 1. Thiruvananthapuram
    "Palayam, Thiruvananthapuram": (8.5029, 76.9537),
    "Kazhakkoottam, Thiruvananthapuram": (8.5686, 76.8731),
    "Thampanoor, Thiruvananthapuram": (8.4907, 76.9528),
    "Pattom, Thiruvananthapuram": (8.5244, 76.9463),
    "Nedumangad, Thiruvananthapuram": (8.6015, 77.0024),
    "Technopark, Thiruvananthapuram": (8.5581, 76.8816),
    "Neyyattinkara, Thiruvananthapuram": (8.4023, 77.0861),
    "Attingal, Thiruvananthapuram": (8.6956, 76.8157),
    "Varkala, Thiruvananthapuram": (8.7379, 76.7163),
    "Kovalam, Thiruvananthapuram": (8.4004, 76.9787),

    # 2. Kollam
    "Chinnakada, Kollam": (8.8856, 76.5864),
    "Kottarakkara, Kollam": (8.9989, 76.7709),
    "Karunagappalli, Kollam": (9.0544, 76.5338),
    "Kundara, Kollam": (8.9602, 76.6822),
    "Paravur, Kollam": (8.8117, 76.6661),
    "Punalur, Kollam": (9.0180, 76.9255),
    "Anchal, Kollam": (8.9288, 76.9061),
    "Chathannoor, Kollam": (8.8617, 76.7219),
    "Sasthamcotta, Kollam": (9.0401, 76.6309),

    # 3. Pathanamthitta
    "Pathanamthitta Town, Pathanamthitta": (9.2648, 76.7870),
    "Thiruvalla, Pathanamthitta": (9.3853, 76.5750),
    "Adoor, Pathanamthitta": (9.1530, 76.7356),
    "Pandalam, Pathanamthitta": (9.2250, 76.6785),
    "Ranni, Pathanamthitta": (9.3869, 76.7858),
    "Konni, Pathanamthitta": (9.2269, 76.8469),

    # 4. Alappuzha
    "Alappuzha Town, Alappuzha": (9.4981, 76.3388),
    "Cherthala, Alappuzha": (9.6836, 76.3361),
    "Kayamkulam, Alappuzha": (9.1748, 76.5013),
    "Mavelikkara, Alappuzha": (9.2450, 76.5372),
    "Chengannur, Alappuzha": (9.3183, 76.6152),
    "Haripad, Alappuzha": (9.2797, 76.4614),

    # 5. Kottayam
    "Kottayam Town, Kottayam": (9.5916, 76.5222),
    "Pala, Kottayam": (9.7139, 76.6825),
    "Changanassery, Kottayam": (9.4428, 76.5364),
    "Ettumanoor, Kottayam": (9.6704, 76.5608),
    "Vaikom, Kottayam": (9.7478, 76.3958),
    "Kanjirappally, Kottayam": (9.5573, 76.7897),

    # 6. Idukki
    "Thodupuzha, Idukki": (9.8959, 76.7184),
    "Kattappana, Idukki": (9.7568, 77.1167),
    "Munnar, Idukki": (10.0889, 77.0595),
    "Adimali, Idukki": (10.0156, 76.9533),
    "Nedumkandam, Idukki": (9.8404, 77.1619),
    "Kumily, Idukki": (9.6031, 77.1615),

    # 7. Ernakulam
    "Kaloor, Ernakulam": (9.9934, 76.2970),
    "Edappally, Ernakulam": (10.0236, 76.3116),
    "Kakkanad, Ernakulam": (10.0159, 76.3419),
    "Aluva, Ernakulam": (10.1076, 76.3516),
    "Fort Kochi, Ernakulam": (9.9658, 76.2421),
    "MG Road, Ernakulam": (9.9749, 76.2845),
    "Vyttila, Ernakulam": (9.9682, 76.3183),
    "Kalamassery, Ernakulam": (10.0558, 76.3220),
    "Perumbavoor, Ernakulam": (10.1151, 76.4770),
    "Muvattupuzha, Ernakulam": (9.9894, 76.5790),
    "Angamaly, Ernakulam": (10.1960, 76.3860),
    "Thrippunithura, Ernakulam": (9.9487, 76.3464),
    "North Paravur, Ernakulam": (10.1446, 76.2273),

    # 8. Thrissur
    "Thrissur Round, Thrissur": (10.5276, 76.2144),
    "Chalakudy, Thrissur": (10.3071, 76.3340),
    "Irinjalakuda, Thrissur": (10.3413, 76.2102),
    "Guruvayur, Thrissur": (10.5940, 76.0369),
    "Kodungallur, Thrissur": (10.2255, 76.1972),
    "Kunnamkulam, Thrissur": (10.6489, 76.0710),
    "Wadakkanchery, Thrissur": (10.6634, 76.2484),

    # 9. Palakkad
    "Palakkad Town, Palakkad": (10.7867, 76.6548),
    "Ottapalam, Palakkad": (10.7719, 76.3772),
    "Shoranur, Palakkad": (10.7618, 76.2712),
    "Chittur, Palakkad": (10.7003, 76.7429),
    "Mannarkkad, Palakkad": (10.9935, 76.4609),
    "Pattambi, Palakkad": (10.8058, 76.1912),

    # 10. Malappuram
    "Malappuram Town, Malappuram": (11.0510, 76.0711),
    "Manjeri, Malappuram": (11.1202, 76.1199),
    "Perinthalmanna, Malappuram": (10.9768, 76.2254),
    "Tirur, Malappuram": (10.9165, 75.9245),
    "Ponnani, Malappuram": (10.7677, 75.9259),
    "Kottakkal, Malappuram": (11.0017, 76.0056),
    "Nilambur, Malappuram": (11.2794, 76.2279),

    # 11. Kozhikode
    "Kozhikode Beach, Kozhikode": (11.2588, 75.7804),
    "Mavoor Road, Kozhikode": (11.2598, 75.7866),
    "Vadakara, Kozhikode": (11.6015, 75.5917),
    "Koyilandy, Kozhikode": (11.4429, 75.6976),
    "Ramanattukara, Kozhikode": (11.1795, 75.8648),
    "Feroke, Kozhikode": (11.1818, 75.8331),
    "Thamarassery, Kozhikode": (11.4150, 75.9369),

    # 12. Wayanad
    "Kalpetta, Wayanad": (11.6103, 76.0828),
    "Sulthan Bathery, Wayanad": (11.6629, 76.2570),
    "Mananthavady, Wayanad": (11.8014, 76.0044),
    "Vythiri, Wayanad": (11.5521, 76.0410),
    "Meenangadi, Wayanad": (11.6562, 76.1683),

    # 13. Kannur
    "Kannur Town, Kannur": (11.8745, 75.3704),
    "Thalassery, Kannur": (11.7491, 75.4890),
    "Payyanur, Kannur": (12.0972, 75.1939),
    "Taliparamba, Kannur": (12.0412, 75.3596),
    "Iritty, Kannur": (11.9840, 75.6768),
    "Mattannur, Kannur": (11.9336, 75.5681),

    # 14. Kasaragod
    "Kasaragod Town, Kasaragod": (12.4996, 74.9869),
    "Kanhangad, Kasaragod": (12.3316, 75.0914),
    "Nileshwaram, Kasaragod": (12.2571, 75.1342),
    "Uppala, Kasaragod": (12.6713, 74.9061),
    "Cheruvathur, Kasaragod": (12.2133, 75.1610),
}

DISTRICTS: List[str] = [
    "Thiruvananthapuram",
    "Kollam",
    "Pathanamthitta",
    "Alappuzha",
    "Kottayam",
    "Idukki",
    "Ernakulam",
    "Thrissur",
    "Palakkad",
    "Malappuram",
    "Kozhikode",
    "Wayanad",
    "Kannur",
    "Kasaragod",
]

LOCALITIES_BY_DISTRICT: Dict[str, List[str]] = {
    district: [loc for loc in LOCALITY_DATA.keys() if loc.endswith(f", {district}")]
    for district in DISTRICTS
}

JOB_CATEGORIES: List[str] = [
    "Retail",
    "Hospitality",
    "Telemarketing",
    "Logistics",
    "Events",
]


def validate_kerala_coordinates(latitude: Any, longitude: Any) -> Tuple[float, float]:
    """
    Validates that latitude and longitude are numeric, within global bounds,
    not swapped, and within Kerala's reasonable geographical boundaries.
    Returns (lat, lon) rounded to 6 decimal places, or raises ValueError.
    """
    if latitude is None or longitude is None:
        raise ValueError("Both latitude and longitude are required.")

    lat_str = str(latitude).strip()
    lon_str = str(longitude).strip()
    if not lat_str or not lon_str:
        raise ValueError("Latitude and longitude cannot be empty.")

    try:
        lat_f = float(lat_str)
        lon_f = float(lon_str)
    except (TypeError, ValueError):
        raise ValueError("Latitude and longitude must be valid numeric values.")

    if math.isnan(lat_f) or math.isnan(lon_f) or math.isinf(lat_f) or math.isinf(lon_f):
        raise ValueError("Latitude and longitude must be finite numbers.")

    if not (-90.0 <= lat_f <= 90.0) or not (-180.0 <= lon_f <= 180.0):
        raise ValueError("Latitude must be between -90 and 90, and longitude between -180 and 180.")

    # Detect accidental latitude/longitude swap (Kerala lat ~8-13, lon ~74.5-77.8)
    if (KERALA_MIN_LON - 0.5 <= lat_f <= KERALA_MAX_LON + 0.5) and (
        KERALA_MIN_LAT - 0.5 <= lon_f <= KERALA_MAX_LAT + 0.5
    ):
        raise ValueError(
            "Latitude and longitude appear to be swapped. For Kerala, latitude is ~8.0–12.9 and longitude is ~74.8–77.7."
        )

    if not (KERALA_MIN_LAT <= lat_f <= KERALA_MAX_LAT) or not (KERALA_MIN_LON <= lon_f <= KERALA_MAX_LON):
        raise ValueError(
            f"Coordinates ({lat_f:.4f}, {lon_f:.4f}) are outside Kerala's boundaries "
            f"(Lat {KERALA_MIN_LAT}–{KERALA_MAX_LAT}, Lon {KERALA_MIN_LON}–{KERALA_MAX_LON})."
        )

    return round(lat_f, 6), round(lon_f, 6)


def format_accuracy_label(accuracy: Optional[str]) -> str:
    """Returns a user-friendly label for a stored location_accuracy value."""
    mapping = {
        "exact": "Exact (Map Pin)",
        "address": "Address Lookup",
        "approximate": "Approximate (Locality Preset)",
    }
    return mapping.get((accuracy or "approximate").lower(), "Approximate (Locality Preset)")


def get_coordinates_for_locality(locality: str) -> Optional[Tuple[float, float]]:
    """Returns (latitude, longitude) for a predefined locality string, or None."""
    if not locality:
        return None
    return LOCALITY_DATA.get(locality.strip())


def resolve_coordinates(
    locality: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> Optional[Tuple[float, float]]:
    """
    Resolves coordinates preferring explicit (latitude, longitude) and falling
    back to the predefined LOCALITY_DATA lookup table.
    """
    if latitude is not None and longitude is not None:
        try:
            return (float(latitude), float(longitude))
        except (TypeError, ValueError):
            pass
    if locality:
        return get_coordinates_for_locality(locality)
    return None


def calculate_distance_coords(
    lat1: Optional[float],
    lon1: Optional[float],
    lat2: Optional[float],
    lon2: Optional[float],
) -> Optional[float]:
    """
    Calculates great-circle distance in kilometers between two (lat, lon) points
    using the Haversine formula. Returns distance rounded to 1 decimal place.
    """
    if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
        return None

    lat1_f, lon1_f = float(lat1), float(lon1)
    lat2_f, lon2_f = float(lat2), float(lon2)

    if abs(lat1_f - lat2_f) < 1e-9 and abs(lon1_f - lon2_f) < 1e-9:
        return 0.0

    phi1 = math.radians(lat1_f)
    phi2 = math.radians(lat2_f)
    delta_phi = math.radians(lat2_f - lat1_f)
    delta_lambda = math.radians(lon2_f - lon1_f)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    a = min(1.0, max(0.0, a))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(EARTH_RADIUS_KM * c, 1)


def calculate_distance(
    loc1: Optional[str],
    loc2: Optional[str],
    coords1: Optional[Tuple[Optional[float], Optional[float]]] = None,
    coords2: Optional[Tuple[Optional[float], Optional[float]]] = None,
) -> Optional[float]:
    """
    Calculates the great-circle distance in kilometers using explicit coordinates
    when available, or static locality lookup otherwise.
    """
    c1 = resolve_coordinates(loc1, *(coords1 if coords1 else (None, None)))
    c2 = resolve_coordinates(loc2, *(coords2 if coords2 else (None, None)))

    if not c1 or not c2:
        return None

    return calculate_distance_coords(c1[0], c1[1], c2[0], c2[1])


def format_distance(distance_km: Optional[float]) -> str:
    """Formats straight-line Haversine distance for display cards and labels."""
    if distance_km is None:
        return "Distance N/A"
    if distance_km == 0.0:
        return "0.0 km (Same location)"
    return f"{distance_km:.1f} km away (straight-line distance)"


def get_district_for_locality(locality: str) -> str:
    """Returns the district name from a locality string or default."""
    for district, loc_list in LOCALITIES_BY_DISTRICT.items():
        if locality in loc_list:
            return district
    if "," in locality:
        parts = locality.split(",")
        candidate = parts[-1].strip()
        for d in DISTRICTS:
            if d.lower() in candidate.lower():
                return d
    return "Ernakulam"


def search_osm_location(query: str, district_hint: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    Queries OpenStreetMap Nominatim for a Kerala place/address and returns
    {'label': str, 'district': str, 'latitude': float, 'longitude': float}, or None.
    """
    global _LAST_NOMINATIM_TS
    clean_q = (query or "").strip()
    if not clean_q:
        return None

    search_text = clean_q
    if district_hint and district_hint.lower() not in clean_q.lower():
        search_text = f"{clean_q}, {district_hint}, Kerala, India"
    elif "kerala" not in clean_q.lower():
        search_text = f"{clean_q}, Kerala, India"

    with _NOMINATIM_LOCK:
        elapsed = time.time() - _LAST_NOMINATIM_TS
        if elapsed < 1.05:
            time.sleep(1.05 - elapsed)
        _LAST_NOMINATIM_TS = time.time()

        resp = requests.get(
            NOMINATIM_SEARCH_URL,
            params={
                "q": search_text,
                "format": "jsonv2",
                "limit": 1,
                "addressdetails": 1,
                "countrycodes": "in",
            },
            headers={"User-Agent": OSM_USER_AGENT},
            timeout=6,
        )
        resp.raise_for_status()
        results = resp.json()

    if not results:
        return None

    top = results[0]
    lat, lon = validate_kerala_coordinates(top["lat"], top["lon"])

    addr = top.get("address", {})
    raw_dist = (
        addr.get("state_district")
        or addr.get("county")
        or district_hint
        or "Ernakulam"
    )
    matched_district = district_hint or "Ernakulam"
    for d in DISTRICTS:
        if d.lower() in str(raw_dist).lower():
            matched_district = d
            break

    place_part = (
        addr.get("suburb")
        or addr.get("neighbourhood")
        or addr.get("town")
        or addr.get("city")
        or addr.get("village")
        or clean_q.split(",")[0].strip()
    )
    label = f"{place_part}, {matched_district}" if matched_district.lower() not in place_part.lower() else place_part

    return {
        "label": label,
        "district": matched_district,
        "latitude": lat,
        "longitude": lon,
        "display_name": top.get("display_name", label),
    }
