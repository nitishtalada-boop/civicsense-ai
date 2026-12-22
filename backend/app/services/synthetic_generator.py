"""
Deterministic synthetic civic complaint generator for CivicSense AI.

Generates >= 580 realistic DEMONSTRATION records modeled on Bengaluru neighborhoods
(clearly flagged as synthetic). Intentionally includes:
  - Multiple paraphrased descriptions, sentence structures, and minor typos per incident
  - Realistic coordinate jitter (25-180 m) around incident points
  - Deliberate HARD NEGATIVES:
      * Identical/near-identical complaints located in DIFFERENT distant wards (>5 km apart)
      * Different incident types sharing the same category in nearby areas
  - Standalone unrelated singleton complaints
  - A small number of rows missing lat/lng coordinates to test graceful null handling
  - Ground-truth incident IDs strictly for offline/isolated evaluation
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

from app.config import SYNTHETIC_CSV_PATH

SEED = 20261222

# Approximate Bengaluru neighborhood centers (clearly labeled as sample demonstration coordinates)
WARDS: Dict[str, Tuple[float, float]] = {
    "Indiranagar": (12.9719, 77.6412),
    "Koramangala": (12.9352, 77.6245),
    "Jayanagar": (12.9250, 77.5938),
    "Whitefield": (12.9698, 77.7500),
    "Hebbal": (13.0358, 77.5970),
    "Malleshwaram": (13.0031, 77.5643),
    "HSR Layout": (12.9116, 77.6389),
    "Electronic City": (12.8456, 77.6603),
    "MG Road": (12.9756, 77.6066),
    "Yelahanka": (13.1007, 77.5963),
    "Banashankari": (12.9255, 77.5468),
    "Marathahalli": (12.9591, 77.6974),
}

# Reusable phrasing templates by incident archetype (paraphrased + colloquial + occasional typo)
INCIDENT_SPECS: List[Dict] = [
    # --- ROAD DAMAGE ---
    {
        "id": "INC-001", "category": "Road damage", "ward": "Indiranagar",
        "landmark": "100 Feet Road CMH Junction", "lat_off": 0.0012, "lon_off": -0.0008,
        "urgency": "Critical", "count": 16, "day_start": 2, "day_span": 10,
        "variants": [
            ("Massive pothole causing accidents at CMH junction", "A huge deep crater has formed on 100 Feet Road right at the CMH signal. Two-wheelers are skidding badly every evening and traffic slows to a crawl."),
            ("Deep road crater on 100ft rd", "Dangerous pothle near CMH metro junction on 100 feet road. Several bikers almost fell down this morning when it filled with rainwater."),
            ("Broken tarmac endangering commuters", "The asphalt has completely caved in at the Indiranagar 100 Feet Rd crossing opp Metro pillar. Please patch this urgently before a fatal crash occurs."),
            ("Large hole in middle of lane", "Right in the center of the carriageway near CMH junction there is a wide pit damaging car suspensions and forcing sudden swerving."),
            ("Unsafe pothole filled with rainwater", "Water hides a very deep pit on 100ft Road signal Indiranagar. Commuters cannot spot the hazard after dark."),
        ],
    },
    {
        "id": "INC-002", "category": "Road damage", "ward": "Koramangala",
        "landmark": "Sony World Signal 80ft Road", "lat_off": -0.0015, "lon_off": 0.0010,
        "urgency": "High", "count": 13, "day_start": 14, "day_span": 14,
        "variants": [
            ("Severely cracked road surface near Sony World", "Multiple uneven patches and broken tar strips near Sony World signal make riding two-wheelers extremely risky."),
            ("Crumbling asphalt at 80ft road signal", "Road layer has peeled off near Sony World junction creating loose gravel and frequent skidding hazards."),
            ("Rough broken carriageway Koramangala", "Vehicles are forced to brake hard over damaged bumpy tarmac right outside Sony World crossing."),
            ("Loose gravel and dug-up stretch on 80ft rd", "An unfinished road patch job left crumbling stone edges near Sony World signal causing punctures daily."),
        ],
    },
    {
        "id": "INC-003", "category": "Road damage", "ward": "Whitefield",
        "landmark": "ITPL Main Road Hope Farm", "lat_off": 0.0020, "lon_off": -0.0014,
        "urgency": "High", "count": 12, "day_start": 5, "day_span": 18,
        "variants": [
            ("Collapsed road shoulder at Hope Farm junction", "The edge of ITPL Main Road near Hope Farm has subsided sharply, narrowing the lane for buses and office shuttles."),
            ("Road edge caved in near Hope Farm", "Severe subsidence along the left lane of ITPL main rd creates a steep drop-off for bikes trying to overtake."),
            ("Sunken pavement forcing traffic jams", "A sunken stretch on Hope Farm road damages truck tires and causes massive morning bottlenecks."),
            ("Deep rut along ITPL main road shoulder", "Heavy rains washed away the side embankment at Hope Farm junction leaving a wide trench beside the lane."),
        ],
    },
    {
        "id": "INC-004", "category": "Road damage", "ward": "Jayanagar",
        "landmark": "4th Block Shopping Complex", "lat_off": 0.0005, "lon_off": 0.0009,
        "urgency": "Medium", "count": 10, "day_start": 25, "day_span": 15,
        "variants": [
            ("Broken footpath slabs outside shopping complex", "Loose and shattered sidewalk tiles near Jayanagar 4th Block complex are tripping elderly pedestrians."),
            ("Damaged pedestrian walkway tiles", "Several stone slabs are missing on the 4th block shopping complex footpath forcing walkers onto the busy road."),
            ("Hazardous uneven sidewalk Jayanagar", "Walking along the 4th Block market pavement is dangerous because concrete slabs wobble and jut upward."),
        ],
    },
    {
        "id": "INC-005", "category": "Road damage", "ward": "Hebbal",
        "landmark": "Flyover Service Road", "lat_off": -0.0011, "lon_off": 0.0015,
        "urgency": "Critical", "count": 14, "day_start": 1, "day_span": 8,
        "variants": [
            ("Unmarked concrete speed breaker causing crashes", "A newly laid steep concrete hump on Hebbal service road lacks white paint or warning signs. Riders hit it at speed and lose control."),
            ("Dangerous unpainted speed bump near Hebbal flyover", "No reflective markings on the tall hump along the airport service lane. Two bikes toppled yesterday night."),
            ("Steep illegal road hump damages vehicles", "Cars scrape their underside on an oversized unmarked speed breaker below Hebbal flyover."),
        ],
    },
    {
        "id": "INC-006", "category": "Road damage", "ward": "Malleshwaram",
        "landmark": "8th Cross Sampige Road", "lat_off": 0.0009, "lon_off": -0.0006,
        "urgency": "Medium", "count": 9, "day_start": 40, "day_span": 12,
        "variants": [
            ("Trench left open after cable laying", "Utility crew dug a narrow trench across Sampige Road 8th Cross and left it unpaved with loose mud."),
            ("Unfinished utility excavation blocking road", "Half the lane on 8th Cross Malleshwaram is covered in gravel after fiber cable digging was abandoned."),
            ("Open cable trench on Sampige rd", "Road cut done for telecom cables has not been restored, making scooter movement very bumpy."),
        ],
    },
    # --- WATER LEAKAGE ---
    {
        "id": "INC-007", "category": "Water leakage", "ward": "HSR Layout",
        "landmark": "Sector 2 27th Main Road", "lat_off": 0.0014, "lon_off": -0.0011,
        "urgency": "Critical", "count": 17, "day_start": 3, "day_span": 9,
        "variants": [
            ("Burst drinking water pipeline flooding 27th Main", "A major Cauvery supply pipe ruptured on 27th Main HSR Sector 2. Thousands of liters of clean drinking water are gushing down the street."),
            ("Massive water pipe leek wasting clean water", "Clean water is shooting upward from a cracked underground main near Sector 2 park. Entire road is submerged."),
            ("Broken municipal supply line in HSR Sector 2", "Heavy water wastage has been happening since dawn from a burst pipeline on 27th Main road; nearby houses lost pressure."),
            ("Flooded street due to ruptured water main", "Potable water is flowing like a river along HSR 27th Main because the supply valve failed and pipe split open."),
            ("Continuous clean water overflow on road", "Urgent repair needed on 27th main pipeline break in HSR layout. Low tap pressure reported across two blocks."),
        ],
    },
    {
        "id": "INC-008", "category": "Water leakage", "ward": "Banashankari",
        "landmark": "3rd Stage Water Tank Circle", "lat_off": -0.0009, "lon_off": 0.0013,
        "urgency": "High", "count": 12, "day_start": 16, "day_span": 14,
        "variants": [
            ("Overhead tank valve leaking continuously", "Water steadily pours out of the junction valve beside Banashankari 3rd Stage overhead tank wasting huge volumes daily."),
            ("Supply valve dripping near water tank circle", "Broken rubber gasket at the tank circle sluice gate causes nonstop seepage across the adjoining lane."),
            ("Steady water wastage from municipal tank pipe", "Clean water keeps trickling down the slope from the leaking feeder valve at 3rd Stage tank circle."),
        ],
    },
    {
        "id": "INC-009", "category": "Water leakage", "ward": "Electronic City",
        "landmark": "Phase 1 Neeladri Road", "lat_off": 0.0017, "lon_off": 0.0005,
        "urgency": "High", "count": 11, "day_start": 28, "day_span": 11,
        "variants": [
            ("Underground water seepage cracking Neeladri road", "Water keeps bubbling up through asphalt cracks on Neeladri Road Phase 1 suggesting a hidden leaking pipe beneath."),
            ("Constant wet patch from sub-surface pipe leak", "Even in dry sunny weather, a wide strip of Neeladri rd stays soaked with fresh water oozing from underground."),
            ("Subterranean pipe burst softening tarmac", "Clear water seepage under the road near Neeladri apartments is eroding the pavement base."),
        ],
    },
    {
        "id": "INC-010", "category": "Water leakage", "ward": "Malleshwaram",
        "landmark": "15th Cross Margosa Road", "lat_off": -0.0012, "lon_off": 0.0008,
        "urgency": "Medium", "count": 9, "day_start": 50, "day_span": 10,
        "variants": [
            ("Muddy contaminated tap water supply", "Homes along 15th Cross Margosa Road are receiving brownish smelly drinking water indicating sewage mixing into a cracked water line."),
            ("Dirty foul-smelling water from household taps", "Municipal water on Margosa rd 15th cross turned murky yellow after Tuesday's supply cycle."),
            ("Possible pipeline contamination near 15th cross", "Residents fear drinking tap water because sediment and odor appeared abruptly on Margosa Road."),
        ],
    },
    {
        "id": "INC-011", "category": "Water leakage", "ward": "Yelahanka",
        "landmark": "New Town Sector A Bus Stop", "lat_off": 0.0008, "lon_off": -0.0016,
        "urgency": "Medium", "count": 10, "day_start": 20, "day_span": 15,
        "variants": [
            ("Broken public tap pouring water near bus stop", "The brass faucet at the Yelahanka Sector A community drinking point is snapped off, flooding the waiting area."),
            ("Missing knob on roadside drinking water stand", "Commuters cannot shut off the community tap beside Sector A bus stop so water streams continuously onto the road."),
            ("Leaking public hydrant by Yelahanka bus stand", "Free-flowing water from a vandalized public tap creates slippery algae right where passengers board buses."),
        ],
    },
    # --- GARBAGE ACCUMULATION ---
    {
        "id": "INC-012", "category": "Garbage accumulation", "ward": "Marathahalli",
        "landmark": "Outer Ring Road Vegetable Market", "lat_off": 0.0011, "lon_off": -0.0012,
        "urgency": "Critical", "count": 18, "day_start": 2, "day_span": 12,
        "variants": [
            ("Rotting vegetable waste pileup behind market", "Heaps of decaying produce and plastic sacks have piled up behind Marathahalli market for five days. Unbearable stench and stray dogs everywhere."),
            ("Huge uncollected garbge dump near ORR market", "Waste collection vans skipped the market lane all week. Rotten food waste is overflowing onto the main footpath."),
            ("Foul smell from overflowing market trash heap", "Flies, rodents, and cattle are feeding on a massive mound of unsegregated garbage beside Marathahalli vegetable market."),
            ("Severe sanitation crisis at market corner", "Shopkeepers keep dumping spoiled vegetables in the open corner creating a breeding ground for mosquitoes and disease."),
            ("Trash mound blocking pedestrian access", "Almost half the walkway outside Marathahalli market is buried under foul-smelling organic refuse and torn bags."),
        ],
    },
    {
        "id": "INC-013", "category": "Garbage accumulation", "ward": "Koramangala",
        "landmark": "5th Block Jyoti Nivas College Road", "lat_off": 0.0010, "lon_off": -0.0009,
        "urgency": "High", "count": 14, "day_start": 8, "day_span": 16,
        "variants": [
            ("Overflowing restaurant waste bins on JNC road", "Food packets and leftover grease spill out of smashed municipal bins outside cafes on Jyoti Nivas College Road."),
            ("Commercial trash dumped nightly on street corner", "Cafes and delivery hubs pile plastic cartons and soggy food waste beside the street corner every morning."),
            ("Stray dogs scattering garbage bags on 5th block rd", "Torn refuse sacks near JNC road litter the whole lane with rotting scraps before collection trucks arrive."),
            ("Bad stench from overflowing roadside dustbins", "The two green bins opposite JNC college entrance haven't been cleared in days and maggots are visible."),
        ],
    },
    {
        "id": "INC-014", "category": "Garbage accumulation", "ward": "Whitefield",
        "landmark": "Varthur Kodi Empty Plot", "lat_off": -0.0016, "lon_off": 0.0009,
        "urgency": "High", "count": 11, "day_start": 30, "day_span": 14,
        "variants": [
            ("Illegal dumping and open burning on vacant plot", "Construction rubble and household plastic are dumped secretly in the vacant site near Varthur Kodi and set ablaze at night."),
            ("Toxic smoke from burning garbage heap", "Someone lights fire to the piled trash inside the empty lot at Varthur Kodi every evening, choking nearby apartments."),
            ("Vacant land turned into unauthorized landfill", "Trucks unload debris and mixed waste overnight inside the unfenced Varthur Kodi plot."),
        ],
    },
    {
        "id": "INC-015", "category": "Garbage accumulation", "ward": "Jayanagar",
        "landmark": "3rd Block Park Gate", "lat_off": -0.0007, "lon_off": -0.0013,
        "urgency": "Medium", "count": 10, "day_start": 45, "day_span": 12,
        "variants": [
            ("Dry leaf piles and garden waste blocking park gate", "Swept branches and rotting leaf sacks sit piled beside Jayanagar 3rd Block park entrance obstructing morning walkers."),
            ("Uncollected horticultural refuse near park", "Garden maintenance waste dumped right outside the walking track gate smells damp and attracts mosquitoes."),
            ("Trash bags stacked along 3rd block park wall", "Residents leave mixed waste bags along the compound wall because the pickup auto changed timings."),
        ],
    },
    {
        "id": "INC-016", "category": "Garbage accumulation", "ward": "Banashankari",
        "landmark": "2nd Stage BDA Complex", "lat_off": 0.0015, "lon_off": 0.0004,
        "urgency": "Medium", "count": 9, "day_start": 60, "day_span": 14,
        "variants": [
            ("Medical and plastic litter around BDA complex", "Used masks, packaging waste, and food wrappers lie scattered around the BDA complex rear parking lot."),
            ("No dustbins leading to open littering", "Shoppers dump bottles and plastic covers openly behind Banashankari BDA complex since public bins were removed."),
            ("Unsanitary back lane behind BDA market", "Stinking wet waste puddles and discarded cartons make the complex rear walkway unusable."),
        ],
    },
    {
        "id": "INC-017", "category": "Garbage accumulation", "ward": "Indiranagar",
        "landmark": "12th Main ESI Hospital Lane", "lat_off": -0.0013, "lon_off": 0.0012,
        "urgency": "High", "count": 11, "day_start": 18, "day_span": 10,
        "variants": [
            ("Construction debris blocking lane near ESI hospital", "Dumped cement chunks, broken bricks, and sand bags take up half the width of the lane beside ESI hospital."),
            ("Building rubble left unattended on footpath", "Demolition debris piled outside the hospital approach lane blocks ambulances and wheelchairs."),
            ("Unlicensed debris dumping on 12th main side road", "A tractor unloaded rubble and concrete blocks overnight near ESI hospital gate."),
        ],
    },
    # --- STREETLIGHT FAILURE ---
    {
        "id": "INC-018", "category": "Streetlight failure", "ward": "MG Road",
        "landmark": "Trinity Circle Metro Approach", "lat_off": 0.0009, "lon_off": 0.0011,
        "urgency": "High", "count": 15, "day_start": 4, "day_span": 10,
        "variants": [
            ("Entire row of streetlamps dead near Trinity Circle", "Eight consecutive LED poles along the Trinity Metro approach are completely dark after 6:30 pm creating a serious safety risk."),
            ("Streeetlight failure plunging metro road into darkness", "No illumination on the stretch linking MG Road to Trinity Circle. Female commuters and pedestrians feel unsafe walking alone."),
            ("Blackout along Trinity Circle pedestrian stretch", "Street lamps stopped switching on since Monday evening near Trinity Metro exit gate."),
            ("Multiple non-functional lighting poles on MG rd", "High-mast and side-lane lamps are totally out near Trinity Circle junction forcing drivers to rely on high beams."),
        ],
    },
    {
        "id": "INC-019", "category": "Streetlight failure", "ward": "HSR Layout",
        "landmark": "Sector 1 Agara Lake Walking Path", "lat_off": -0.0015, "lon_off": -0.0007,
        "urgency": "High", "count": 12, "day_start": 12, "day_span": 13,
        "variants": [
            ("Pitch dark lakeside road outside Agara Lake", "The outer perimeter lights near Agara Lake gate stay off every night making evening walks dangerous."),
            ("Solar street lamps dead beside Agara entrance", "Battery-backed lighting poles along the Sector 1 lake walkway stopped glowing two weeks ago."),
            ("Dark stretch attracting anti-social activity", "Without functioning streetlamps near Agara Lake fence, the entire footpath becomes completely unlit by 7 pm."),
        ],
    },
    {
        "id": "INC-020", "category": "Streetlight failure", "ward": "Yelahanka",
        "landmark": "Doddaballapur Main Road Underpass", "lat_off": -0.0010, "lon_off": 0.0014,
        "urgency": "Critical", "count": 13, "day_start": 6, "day_span": 9,
        "variants": [
            ("Zero lighting inside railway underpass", "All ceiling tube lights inside the Yelahanka railway underpass are fused. Drivers enter total darkness at high speed."),
            ("Dangerous dark underpass near Yelahanka", "Commuters cannot see potholes or pedestrians walking inside the Doddaballapur rd underpass after sunset."),
            ("Complete lighting outage inside subway tunnel", "Urgent replacement needed for dead overhead fixtures in Yelahanka rail underpass."),
        ],
    },
    {
        "id": "INC-021", "category": "Streetlight failure", "ward": "Electronic City",
        "landmark": "Phase 2 Infosys Avenue", "lat_off": -0.0014, "lon_off": -0.0011,
        "urgency": "Medium", "count": 10, "day_start": 33, "day_span": 15,
        "variants": [
            ("Flickering strobe-like LED lamps on Infosys Avenue", "Three streetlamps keep blinking rapidly every second at night near Phase 2 bus bay, distracting drivers."),
            ("Malfunctioning blinking street lights", "Faulty LED drivers cause harsh flickering along the Infosys Avenue median strip."),
            ("Intermittent lighting outage Phase 2 main road", "Lamps switch on for ten minutes then cut out completely on Electronic City Phase 2 avenue."),
        ],
    },
    {
        "id": "INC-022", "category": "Streetlight failure", "ward": "Hebbal",
        "landmark": "RT Nagar Main Cross", "lat_off": 0.0013, "lon_off": -0.0010,
        "urgency": "Medium", "count": 9, "day_start": 55, "day_span": 14,
        "variants": [
            ("Streetlights stuck on all day wasting electricity", "Nearly ten poles along RT Nagar cross remain brightly lit in full midday sun because the timer relay is broken."),
            ("Daytime burning streetlights near Hebbal", "Automatic dusk-to-dawn switch appears jammed; municipal lamps run continuously through the afternoon."),
            ("Timer fault keeps street lamps glowing at noon", "Wasted power observed on RT Nagar main lane where streetlights never switch off after sunrise."),
        ],
    },
    {
        "id": "INC-023", "category": "Streetlight failure", "ward": "Jayanagar",
        "landmark": "9th Block East End Signal", "lat_off": 0.0016, "lon_off": 0.0007,
        "urgency": "High", "count": 10, "day_start": 22, "day_span": 12,
        "variants": [
            ("Leaning rusted streetlight pole with exposed wires", "A corroded lamp post near East End signal tilts dangerously over the sidewalk with live junction box cover missing."),
            ("Open electrical box on tilting light pole", "Sparking naked wires dangle at child height on the bent lamp post opposite 9th Block bakery."),
            ("Unsafe tilted street lamp risking electrocution", "Pole number 14 near East End junction looks ready to collapse during heavy wind."),
        ],
    },
    # --- DRAINAGE PROBLEMS ---
    {
        "id": "INC-024", "category": "Drainage problems", "ward": "Marathahalli",
        "landmark": "Bridge Service Road Underpass", "lat_off": -0.0014, "lon_off": 0.0013,
        "urgency": "Critical", "count": 17, "day_start": 1, "day_span": 9,
        "variants": [
            ("Severe storm drain blockage causing knee-deep waterlogging", "After even 15 minutes of rain, rainwater pools knee-deep under Marathahalli bridge because stormwater grates are choked with plastic."),
            ("Flash flooding at Marathahalli underpass", "Clogged draiange inlets turned the service road into a lake. Three cars stalled mid-water this morning."),
            ("Choked roadside storm drains submerging lane", "Thick silt and trash completely block the stormwater drains under Marathahalli bridge trapping dirty runoff."),
            ("Massive waterlogging blocking morning commute", "Buses cannot pass through the flooded depression beneath Marathahalli bridge; immediate desilting required."),
            ("Blocked culverts trapping stagnant rainwater", "Muddy water sits for two days after rain because outflow pipes near the bridge are fully jammed."),
        ],
    },
    {
        "id": "INC-025", "category": "Drainage problems", "ward": "Koramangala",
        "landmark": "4th Block ST Bed Layout", "lat_off": -0.0008, "lon_off": -0.0015,
        "urgency": "Critical", "count": 14, "day_start": 7, "day_span": 11,
        "variants": [
            ("Open overflowing sewage manhole on ST Bed road", "Black foul-smelling sewage keeps bubbling out of a cracked manhole near 4th Block ST Bed park, flooding house gates."),
            ("Sewage backup flooding residential lane", "Raw wastewater overflows continuously from the choked underground sewer chamber on ST Bed main cross."),
            ("Broken manhole leaking raw sewage", "Horrible stench and unhygienic black sludge cover the entire street outside ST Bed corner homes."),
            ("Overflowng sanitary chamber needs jetting", "Sewage backs up into ground-floor drains whenever the manhole near ST Bed park fills up."),
        ],
    },
    {
        "id": "INC-026", "category": "Drainage problems", "ward": "Indiranagar",
        "landmark": "6th Main Defence Colony", "lat_off": 0.0007, "lon_off": 0.0015,
        "urgency": "High", "count": 12, "day_start": 19, "day_span": 13,
        "variants": [
            ("Missing iron manhole cover creating death trap", "The heavy circular grate over the deep storm drain on 6th Main Defence Colony is missing; someone stuck a tree branch inside to warn cars."),
            ("Uncovered deep drain opening on footpath", "Pedestrians can easily fall into the wide open drainage shaft along Defence Colony 6th Main after dark."),
            ("Exposed sewage pit without lid", "Broken slab left a huge gaping hole over the roadside drain near 6th Main corner."),
        ],
    },
    {
        "id": "INC-027", "category": "Drainage problems", "ward": "Hebbal",
        "landmark": "Manyata Tech Park Back Gate", "lat_off": 0.0010, "lon_off": 0.0012,
        "urgency": "High", "count": 11, "day_start": 35, "day_span": 14,
        "variants": [
            ("Stagnant foul drain water breeding mosquitoes", "Sludge-filled open drain outside Manyata back gate has stopped flowing completely, causing severe mosquito infestation."),
            ("Blocked open nala near tech park rear exit", "Plastic bottles and construction mud choke the roadside channel creating dark green stagnant pools."),
            ("Mosquito swarm from choked storm drain", "Nearby PG residents complain of dengue risk due to stationary dirty water outside Manyata gate 5."),
        ],
    },
    {
        "id": "INC-028", "category": "Drainage problems", "ward": "Banashankari",
        "landmark": "Katriguppe Signal", "lat_off": -0.0016, "lon_off": -0.0009,
        "urgency": "Medium", "count": 10, "day_start": 48, "day_span": 12,
        "variants": [
            ("Collapsed concrete drain slab near Katriguppe signal", "The reinforced slab covering the side stormwater channel broke under a delivery truck wheel leaving sharp rebar exposed."),
            ("Cracked stormwater culvert cover at junction", "A gaping hole opened in the concrete roadside drain slab right beside Katriguppe bus bay."),
            ("Shattered roadside gutter lid endangering pedestrians", "Two broken cover plates over the open gutter pose a serious tripping hazard near Katriguppe crossing."),
        ],
    },
    {
        "id": "INC-029", "category": "Drainage problems", "ward": "Malleshwaram",
        "landmark": "11th Cross Sankey Tank Road", "lat_off": 0.0014, "lon_off": 0.0005,
        "urgency": "Medium", "count": 9, "day_start": 62, "day_span": 13,
        "variants": [
            ("Sewage odor rising from road gully traps", "Strong rotten-egg smell emanates constantly from three storm-sewer traps near Sankey Tank corner."),
            ("Foul gas smell from clogged roadside drain", "Residents cannot keep windows open along 11th Cross due to unbearable sewer odor coming from drain vents."),
            ("Silt buildup causing persistent drain stench", "Thick black sludge trapped inside the 11th Cross gutter grates releases foul smell all afternoon."),
        ],
    },
    # --- OTHER CIVIC ISSUES ---
    {
        "id": "INC-030", "category": "Other civic issues", "ward": "MG Road",
        "landmark": "Cubbon Park Metro Exit", "lat_off": -0.0010, "lon_off": -0.0012,
        "urgency": "High", "count": 11, "day_start": 10, "day_span": 15,
        "variants": [
            ("Broken traffic signal stuck on red causing chaos", "The automated signal head at Cubbon Park Metro exit stopped cycling and stays frozen on red, forcing manual honking mayhem."),
            ("Non-functioning traffic light at busy junction", "No green timer displays on the east-bound signal near Cubbon Park station leading to near-collisions."),
            ("Power outage knocks out intersection signal", "Commuters dart blindly across the junction outside Cubbon Park Metro because signal lights went completely blank."),
        ],
    },
    {
        "id": "INC-031", "category": "Other civic issues", "ward": "HSR Layout",
        "landmark": "Sector 3 19th Main", "lat_off": 0.0006, "lon_off": 0.0016,
        "urgency": "Medium", "count": 10, "day_start": 27, "day_span": 14,
        "variants": [
            ("Low-hanging overhead electric cables across street", "Tangled black internet and power wires droop dangerously low on 19th Main Sector 3, snagging tall vans and scooters."),
            ("Dangling messy utility wires hazard", "Bundles of snapped broadband and electrical cables hang across the sidewalk right outside the bakery on 19th Main."),
            ("Sagging live wire threat after storm", "Heavy wind pulled down a thick overhead cable span across HSR 19th Main requiring urgent restringing."),
        ],
    },
    {
        "id": "INC-032", "category": "Other civic issues", "ward": "Jayanagar",
        "landmark": "Madhavan Park East Gate", "lat_off": -0.0013, "lon_off": 0.0011,
        "urgency": "Medium", "count": 9, "day_start": 38, "day_span": 12,
        "variants": [
            ("Dangerous split tree branch overhanging road", "A huge dead rain-tree bough cracked during last night's breeze and hangs directly over moving traffic outside Madhavan Park."),
            ("Partially fallen tree limb obstructing lane", "Heavy cracked branch could snap onto passing cars anytime beside Madhavan Park east entrance."),
            ("Overgrown tree needs urgent pruning", "Low heavy limbs block visibility and scrape bus roofs near Madhavan Park gate."),
        ],
    },
    {
        "id": "INC-033", "category": "Other civic issues", "ward": "Whitefield",
        "landmark": "Kundalahalli Gate Bus Shelter", "lat_off": 0.0012, "lon_off": 0.0016,
        "urgency": "Medium", "count": 9, "day_start": 42, "day_span": 16,
        "variants": [
            ("Broken roof sheet at Kundalahalli bus shelter", "The tin roof panel on the bus stop shelter collapsed leaving commuters soaked during rain and sharp edges jutting out."),
            ("Damaged passenger waiting shed", "Rusted seating bench and torn metal canopy make Kundalahalli Gate bus stop unsafe for schoolchildren."),
            ("Encroached vandalized bus bay shelter", "Posters and broken glass litter the waiting shed at Kundalahalli Gate; commuters stand on the active carriageway."),
        ],
    },
    {
        "id": "INC-034", "category": "Other civic issues", "ward": "Yelahanka",
        "landmark": "Mother Dairy Circle", "lat_off": 0.0011, "lon_off": -0.0005,
        "urgency": "High", "count": 10, "day_start": 15, "day_span": 11,
        "variants": [
            ("Aggressive stray dog pack chasing two-wheelers", "A pack of eight stray dogs aggressively chases bikers near Mother Dairy Circle every night; two riders suffered bites last week."),
            ("Stray dog menace near school bus pickup", "Parents are scared waiting at Mother Dairy Circle as agitated street dogs surround schoolchildren."),
            ("Urgent sterilization drive needed for stray pack", "Repeated dog-bite incidents reported near Mother Dairy junction after dark."),
        ],
    },
    {
        "id": "INC-035", "category": "Other civic issues", "ward": "Electronic City",
        "landmark": "Hosur Road Foot Overbridge", "lat_off": -0.0006, "lon_off": 0.0014,
        "urgency": "Low", "count": 8, "day_start": 65, "day_span": 15,
        "variants": [
            ("Defunct escalator at pedestrian foot overbridge", "The escalator going up the Hosur Road FOB has been shut down for a month forcing seniors to climb steep stairs."),
            ("FOB elevator out of order", "Physically challenged pedestrians cannot cross Hosur Road safely because the foot overbridge lift shows error constantly."),
            ("Broken lift and dirty stairs on skywalk", "Stairs on Electronic City FOB are littered and the mechanized lift has remained locked."),
        ],
    },
]

# DELIBERATE HARD NEGATIVES:
# Nearly IDENTICAL descriptions placed in DIFFERENT distant wards (>5 km apart).
# Must remain SEPARATE ground-truth incidents to verify geo-disambiguation (Limitation #3)!
HARD_NEGATIVE_TWINS: List[Tuple[str, str, str, str, str, str, str, str, str, str]] = [
    # (category, title, description, ward_a, landmark_a, ward_b, landmark_b, urgency, gt_prefix)
    (
        "Road damage",
        "Deep pothole near main signal blocking traffic",
        "A very large deep pothole has opened right beside the main traffic signal causing bikes to skid dangerously every evening.",
        "Yelahanka", "Yelahanka Police Station Signal",
        "Electronic City", "Konappana Agrahara Signal",
        "High", "INC-TWIN-01",
    ),
    (
        "Water leakage",
        "Clean water pipeline burst flooding the road",
        "A major underground drinking water pipe burst early morning and clean potable water is gushing continuously across the main street.",
        "Whitefield", "Brookefield Signal",
        "Malleshwaram", "8th Main Circle",
        "Critical", "INC-TWIN-02",
    ),
    (
        "Garbage accumulation",
        "Uncollected garbage pile causing foul stench",
        "Large heap of mixed household garbage and rotting food has not been collected for five days, creating terrible odor and attracting stray dogs.",
        "Hebbal", "Kempapura Cross",
        "Banashankari", "Hosakerehalli Cross",
        "High", "INC-TWIN-03",
    ),
    (
        "Streetlight failure",
        "Streetlights not working on entire lane",
        "Every single streetlamp pole along the main approach road has been completely dark for four consecutive nights making walking unsafe.",
        "Indiranagar", "Old Airport Road Exit",
        "Banashankari", "Uttarahalli Main Cross",
        "High", "INC-TWIN-04",
    ),
    (
        "Drainage problems",
        "Storm drain clogged causing severe waterlogging",
        "Roadside stormwater drain is completely blocked with plastic waste and silt, causing heavy waterlogging across both lanes whenever it rains.",
        "Yelahanka", "Attur Layout Cross",
        "HSR Layout", "Sector 7 Service Road",
        "Critical", "INC-TWIN-05",
    ),
    (
        "Other civic issues",
        "Traffic signal stopped working at junction",
        "The intersection traffic light went completely blank during peak hours causing total traffic gridlock and dangerous near-misses.",
        "Whitefield", "Kadugodi Bridge Signal",
        "Jayanagar", "South End Circle",
        "High", "INC-TWIN-06",
    ),
]

# Standalone unrelated noise complaints (each gets its own singleton ground-truth ID)
SINGLETON_COMPLAINTS: List[Tuple[str, str, str, str, str, str]] = [
    ("Other civic issues", "Unauthorized loudspeaker noise past midnight", "A banquet hall near the residential lane blasts loud DJ music well past 12:30 am every weekend.", "Indiranagar", "HAL 2nd Stage", "Medium"),
    ("Other civic issues", "Faded zebra crossing outside primary school", "White crosswalk stripes vanished outside the school gate so speeding cars ignore student crossings.", "Jayanagar", "5th Block School Rd", "High"),
    ("Road damage", "Missing reflector studs on curved flyover ramp", "Night drivers struggle to judge the sharp bend on the flyover loop because cat-eye reflectors broke off.", "Hebbal", "Outer Ring Ramp", "Medium"),
    ("Other civic issues", "Park drinking water cooler broken", "The stainless steel public water cooler inside the community park has no cooling and a loose switch.", "Malleshwaram", "Sankey Park Gate", "Low"),
    ("Other civic issues", "Illegal banner hoarding blocking road sign", "A giant commercial flex banner covers the directional signboard right before the major turn.", "MG Road", "Brigade Rd Corner", "Low"),
    ("Other civic issues", "Broken wooden benches in children play zone", "Two rusted iron park benches have protruding sharp bolts near the swing area.", "HSR Layout", "Sector 4 Park", "Medium"),
    ("Water leakage", "Sprinkler system flooding walking track", "Automated park sprinklers stay jammed pointing outward onto the jogging path soaking visitors.", "Koramangala", "6th Block Park", "Low"),
    ("Garbage accumulation", "E-waste dumped behind transformer yard", "Broken monitors, tangled batteries, and fluorescent tubes were left illegally beside the power box.", "Whitefield", "Channasandra Main", "High"),
    ("Streetlight failure", "Glare from misaligned floodlight blinding drivers", "A newly installed high-wattage mast lamp tilts horizontally shining directly into oncoming windshields.", "Marathahalli", "Spice Garden", "Medium"),
    ("Drainage problems", "Industrial paint discharge turning canal blue", "Chemical-smelling blue liquid flows into the small open channel behind the workshop lane.", "Electronic City", "Phase 1 Industrial Area", "Critical"),
    ("Other civic issues", "Encroached parking on bicycle lane", "Commercial tempo vehicles park overnight on the newly painted green cycle track.", "MG Road", "St Marks Road", "Low"),
    ("Road damage", "Open iron rebar jutting from median curb", "A crashed divider left twisted steel rods poking out into the fast lane.", "Banashankari", "Outer Ring Rd", "High"),
    ("Other civic issues", "Abandoned rusted car gathering dust", "An unclaimed vehicle without plates has been parked on the narrow cross street for six months.", "Yelahanka", "Sector B 3rd Cross", "Low"),
    ("Other civic issues", "Graffiti covering heritage plaque", "Spray paint vandalized the neighborhood history board at the municipal square.", "Malleshwaram", "18th Cross Square", "Low"),
    ("Other civic issues", "Public toilet locked during morning hours", "The newly built civic restroom outside the market stays locked until 10 am with no attendant.", "Koramangala", "8th Block Market", "Medium"),
    ("Drainage problems", "Sump pump motor noisy at night", "The municipal booster pump installed next to the drain rattles loudly throughout the night.", "Jayanagar", "7th Block Pump House", "Low"),
    ("Other civic issues", "Beehive hanging above school entrance", "A large honeycomb formed under the concrete arch of the government school gate posing sting danger.", "Indiranagar", "Domlur Layout", "High"),
    ("Other civic issues", "Missing street name board at crossroad", "Emergency ambulances struggle to find houses because the blue sign board broke off last monsoon.", "HSR Layout", "Sector 6 14th Main", "Low"),
    ("Other civic issues", "Broken CCTV pole near junction", "The surveillance camera pole leans awkwardly with detached power conduit hanging loose.", "MG Road", "Anil Kumble Circle", "Medium"),
    ("Road damage", "Slippery oil spill on turning lane", "A leaking diesel truck left a dark oily slick across the turning radius near the petrol pump.", "Hebbal", "Nagawara Signal", "Critical"),
    ("Water leakage", "Excessive borewell runoff freezing traffic", "Private tanker filling spills murky water continuously over the sidewalk creating puddles.", "Whitefield", "Kadugodi Main", "Medium"),
    ("Garbage accumulation", "Dead animal carcass unremoved beside divider", "A stray dog hit by a vehicle lies uncollected on the side margin creating a severe health hazard.", "Marathahalli", "AECS Layout Signal", "High"),
    ("Other civic issues", "Damaged bus route display LED board", "The digital arrival board at the smart bus shelter shows garbled pixels and wrong timings.", "Electronic City", "Wipro Gate Stop", "Low"),
    ("Other civic issues", "Dust cloud from uncovered sand truck depot", "Cement trucks drop fine powder onto neighboring balconies all afternoon without tarpaulin covers.", "Yelahanka", "Kogilu Cross", "Medium"),
    ("Drainage problems", "Swimming pool backwash dumped into street", "Chlorinated soapy water floods the sloping lane every Friday evening from a nearby club.", "Koramangala", "1st Block 12th Main", "Low"),
    ("Other civic issues", "Malfunctioning pedestrian crossing push button", "Audio beep and walk timer button at the school crossing stopped responding to taps.", "Jayanagar", "East End Circle", "Medium"),
    ("Road damage", "Concrete mix spilled and hardened on asphalt", "A mixer truck dropped wet concrete lumps that dried into jagged ridges on the left lane.", "Banashankari", "Devegowda Pump", "High"),
    ("Other civic issues", "Broken compound wall of municipal school", "A ten-foot stretch of brick boundary wall collapsed onto the footpath after heavy rains.", "Malleshwaram", "West Park Rd", "High"),
    ("Streetlight failure", "Park amphitheater spotlights vandalized", "Shattered glass covers and ripped sockets leave the open community stage dark and hazardous.", "HSR Layout", "Sector 1 Park", "Low"),
    ("Other civic issues", "Unregulated street vendor gas cylinders on footpath", "Five open LPG burners operate dangerously close to an active electrical junction box.", "Indiranagar", "Old Madras Rd", "Critical"),
    ("Other civic issues", "Noise pollution from overnight concrete breaker", "Heavy jackhammer drilling continues at 2 am without any posted municipal night-work permit.", "Whitefield", "Bellandur Border", "Medium"),
    ("Other civic issues", "Missing ramp rails for wheelchair users", "The steep concrete ramp at the ward office lacks support railings making it unusable for seniors.", "Hebbal", "Ward 19 Office", "Medium"),
    ("Water leakage", "Fire hydrant leaking near petrol station", "Red roadside hydrant dribbles steady water creating slippery moss near the exit driveway.", "MG Road", "Residency Rd", "Medium"),
    ("Other civic issues", "Open construction pit without barricade tape", "Excavation for a basement right beside the public road has no safety netting or warning beacons.", "Marathahalli", "Munnekollal", "Critical"),
    ("Other civic issues", "Broken gym equipment in open-air park", "The pull-up bar and elliptical lever snapped off inside the municipal fitness corner.", "Yelahanka", "Satellite Town Park", "Low"),
    ("Garbage accumulation", "Poultry feather waste dumped near lake bed", "Unlicensed meat shop leaves foul-smelling feather sacks beside the storm inlet to the lake.", "Banashankari", "Channasandra Lake", "High"),
    ("Other civic issues", "Signal camera flash blinding late-night cyclists", "Over-bright enforcement flash unit fires repeatedly without vehicle violation.", "Electronic City", "Phase 1 Toll Gate", "Low"),
    ("Road damage", "Sunken rail level crossing rubber mats", "Loose rubber plates at the unmanned crossing catch thin bicycle tires and wobble loudly.", "Whitefield", "Hoodi Halt", "High"),
    ("Other civic issues", "Illegally dumped chemical drums behind warehouse", "Six rusted sealed barrels marked flammable sit uncovered beside a public footpath.", "Hebbal", "Peenya Border Rd", "Critical"),
    ("Other civic issues", "Missing manhole lock latch near primary clinic", "The hinged inspection cover pops open noisily every time a bus tire rolls across it.", "Jayanagar", "2nd Block Clinic", "Medium"),
    ("Other civic issues", "Overgrown lantana weeds blocking corner sightline", "Tall wild bushes completely hide approaching scooters at the T-junction blind spot.", "Koramangala", "3rd Block 10th Cross", "Medium"),
    ("Streetlight failure", "Low flickering garden bollard lamps near metro", "Only two of twelve walkway bollards function along the shaded metro feeder path.", "Indiranagar", "Swami Vivekananda Rd", "Low"),
    ("Other civic issues", "Damaged public bicycle docking terminal", "The QR scanner screen is cracked and three rental slots refuse to release cycles.", "MG Road", "Church Street", "Low"),
    ("Other civic issues", "Broken speed limit signage pole on bend", "A bent metal sign pole hangs sideways across the footpath shoulder near the bridge.", "Marathahalli", "Kalamandir Stretch", "Medium"),
]

# Light realistic spelling perturbations occasionally applied for robustness testing
TYPO_SUBS = [
    ("pothole", "pothle"),
    ("garbage", "garbge"),
    ("leakage", "leekage"),
    ("leaking", "leking"),
    ("drainage", "draiange"),
    ("streetlight", "streeetlight"),
    ("overflowing", "overflowng"),
    ("road ", "rd "),
    ("near ", "nr "),
    ("opposite ", "opp "),
]

OPENERS = [
    "",
    "Urgent attention needed: ",
    "Local residents report that ",
    "Please look into this — ",
    "Since last few days, ",
    "Repeated issue: ",
]

CLOSERS = [
    "",
    " Please resolve at the earliest.",
    " Requesting immediate municipal inspection.",
    " Many commuters are affected every day.",
    " Kindly send a maintenance crew soon.",
]


def _jitter(val: float, rng: random.Random, scale: float = 0.0012) -> float:
    return round(val + rng.uniform(-scale, scale), 6)


def _maybe_perturb(text: str, rng: random.Random) -> str:
    result = text
    if rng.random() < 0.22:
        src, dst = rng.choice(TYPO_SUBS)
        if src in result.lower():
            idx = result.lower().find(src)
            result = result[:idx] + dst + result[idx + len(src):]
    return result


def generate_synthetic_records(seed: int = SEED) -> List[Dict]:
    rng = random.Random(seed)
    today = date(2026, 12, 20)
    records: List[Dict] = []
    idx = 1

    # 1. Core multi-complaint incidents (~400+ records)
    for spec in INCIDENT_SPECS:
        base_lat, base_lon = WARDS[spec["ward"]]
        inc_lat = base_lat + spec["lat_off"]
        inc_lon = base_lon + spec["lon_off"]
        for k in range(spec["count"]):
            title_base, desc_base = spec["variants"][k % len(spec["variants"])]
            opener = rng.choice(OPENERS) if k >= len(spec["variants"]) else ""
            closer = rng.choice(CLOSERS) if rng.random() < 0.65 else ""
            desc = _maybe_perturb(f"{opener}{desc_base}{closer}".strip(), rng)
            title = _maybe_perturb(title_base, rng)
            # Slight urgency variability within same incident cluster (realistic citizen perception)
            urg = spec["urgency"]
            if rng.random() < 0.20:
                if urg == "Critical":
                    urg = "High"
                elif urg == "High":
                    urg = rng.choice(["Medium", "Critical"])
                elif urg == "Medium":
                    urg = rng.choice(["Low", "High"])
            days_ago = spec["day_start"] + rng.randint(0, spec["day_span"])
            sub_date = (today - timedelta(days=days_ago)).isoformat()

            # Leave ~2.5% of coordinates blank to exercise missing-coordinate handling honestly
            if rng.random() < 0.025:
                lat_val, lon_val = "", ""
            else:
                lat_val = _jitter(inc_lat, rng, scale=0.0010)
                lon_val = _jitter(inc_lon, rng, scale=0.0010)

            records.append({
                "complaint_id": f"CS-DEMO-{idx:04d}",
                "complaint_title": title,
                "complaint_description": desc,
                "category": spec["category"],
                "location": f"{spec['ward']} - {spec['landmark']}",
                "latitude": lat_val,
                "longitude": lon_val,
                "submitted_date": sub_date,
                "urgency": urg,
                "ground_truth_incident_id": spec["id"],
            })
            idx += 1

    # 2. Hard-negative geographic twin pairs (6 pairs × 2 sites × 3 reports = 36 records)
    for cat, title, desc, ward_a, lm_a, ward_b, lm_b, urg, gt_prefix in HARD_NEGATIVE_TWINS:
        for side, (ward, lm) in [("A", (ward_a, lm_a)), ("B", (ward_b, lm_b))]:
            b_lat, b_lon = WARDS[ward]
            for r in range(3):
                suffix = ["", " Reported again this morning.", " Commuters request urgent repair."][r]
                days_ago = rng.randint(3, 35)
                records.append({
                    "complaint_id": f"CS-DEMO-{idx:04d}",
                    "complaint_title": title,
                    "complaint_description": f"{desc}{suffix}",
                    "category": cat,
                    "location": f"{ward} - {lm}",
                    "latitude": _jitter(b_lat, rng, scale=0.0007),
                    "longitude": _jitter(b_lon, rng, scale=0.0007),
                    "submitted_date": (today - timedelta(days=days_ago)).isoformat(),
                    "urgency": urg,
                    "ground_truth_incident_id": f"{gt_prefix}-{side}",
                })
                idx += 1

    # 3. Standalone unrelated noise/singleton complaints (44 records)
    for s_idx, (cat, title, desc, ward, lm, urg) in enumerate(SINGLETON_COMPLAINTS, start=1):
        b_lat, b_lon = WARDS[ward]
        days_ago = rng.randint(1, 88)
        records.append({
            "complaint_id": f"CS-DEMO-{idx:04d}",
            "complaint_title": title,
            "complaint_description": desc,
            "category": cat,
            "location": f"{ward} - {lm}",
            "latitude": _jitter(b_lat, rng, scale=0.0040),
            "longitude": _jitter(b_lon, rng, scale=0.0040),
            "submitted_date": (today - timedelta(days=days_ago)).isoformat(),
            "urgency": urg,
            "ground_truth_incident_id": f"INC-SINGLE-{s_idx:03d}",
        })
        idx += 1

    # 4. Add ~90 realistic follow-up citizen reports across high-volume incidents to reach ~580+ records
    high_volume_specs = [s for s in INCIDENT_SPECS if s["count"] >= 11]
    extra_needed = max(0, 580 - len(records))
    for _ in range(extra_needed):
        spec = rng.choice(high_volume_specs)
        base_lat, base_lon = WARDS[spec["ward"]]
        inc_lat = base_lat + spec["lat_off"]
        inc_lon = base_lon + spec["lon_off"]
        title_base, desc_base = rng.choice(spec["variants"])
        opener = rng.choice(["Follow-up report: ", "Still unresolved — ", "Second complaint this week: ", "Neighbors also flagged that "])
        desc = _maybe_perturb(f"{opener}{desc_base} {rng.choice(CLOSERS)}".strip(), rng)
        days_ago = spec["day_start"] + rng.randint(0, spec["day_span"] + 5)
        records.append({
            "complaint_id": f"CS-DEMO-{idx:04d}",
            "complaint_title": _maybe_perturb(title_base, rng),
            "complaint_description": desc,
            "category": spec["category"],
            "location": f"{spec['ward']} - {spec['landmark']}",
            "latitude": _jitter(inc_lat, rng, scale=0.0011),
            "longitude": _jitter(inc_lon, rng, scale=0.0011),
            "submitted_date": (today - timedelta(days=days_ago)).isoformat(),
            "urgency": spec["urgency"],
            "ground_truth_incident_id": spec["id"],
        })
        idx += 1

    rng.shuffle(records)
    # Re-assign sequential IDs after shuffling so ordering is realistic
    for new_i, rec in enumerate(records, start=1):
        rec["complaint_id"] = f"CS-DEMO-{new_i:04d}"
    return records


def write_synthetic_csv(output_path: Path = SYNTHETIC_CSV_PATH) -> Tuple[Path, int]:
    records = generate_synthetic_records()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "complaint_id",
        "complaint_title",
        "complaint_description",
        "category",
        "location",
        "latitude",
        "longitude",
        "submitted_date",
        "urgency",
        "ground_truth_incident_id",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)
    return output_path, len(records)


if __name__ == "__main__":
    path, count = write_synthetic_csv()
    print(f"Generated {count} synthetic demonstration complaints -> {path}")
