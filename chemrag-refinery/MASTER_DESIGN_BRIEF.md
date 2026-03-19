# ChemRAG Refinery Simulator — Complete Architecture Spec v2.0
## Full-Stack Digital Twin with 3D Live Plant Visualisation

---

## SECTION 1 — PROJECT IDENTITY

ChemRAG Refinery Simulator is a free, AI-powered, India-first, full-stack digital twin of a complete crude oil refinery.

The user picks a crude, sets operating conditions, and the entire plant recalculates in real time. Every unit is interconnected. Changing one parameter causes a domino effect through all downstream units — exactly as a real refinery behaves.

**Three views exist simultaneously:**
1. **2D Dashboard** — live KPIs, animated P&ID flowsheet, charts
2. **3D Plant View** — full 360° Three.js model, particles, heat map
3. **Unit Detail** — animated 2D cross-section of any unit

**Unique differentiators vs commercial simulators:**
- Free and open-source
- AI co-pilot explains every result in plain English
- India-specific: BS-VI specs, Indian crudes, IOCL/BPCL/HPCL data
- Educational mode with guided tours and exercises
- Integrated with ChemRAG knowledge base

---

## SECTION 2 — COMPLETE PROJECT STRUCTURE

```
chemrag-refinery/
│
├── backend/                        Python 3.11 simulation engine
│   ├── core/
│   │   ├── stream.py               Stream dataclass — the backbone
│   │   └── base_unit.py            Abstract UnitModel interface
│   │
│   ├── units/                      One file per process unit
│   │   ├── desalter.py             Electrostatic desalter
│   │   ├── preheat_train.py        HX network with fouling factor
│   │   ├── cdu.py                  Atmospheric distillation
│   │   ├── vdu.py                  Vacuum distillation
│   │   ├── fcc.py                  FCC — 4-lump + regenerator
│   │   ├── hcu.py                  Hydrocracker — 2-stage
│   │   ├── coker.py                Delayed coker — drum cycle
│   │   ├── nht.py                  Naphtha hydrotreater
│   │   ├── dht.py                  Diesel hydrotreater
│   │   ├── kero_ht.py              Kerosene/jet fuel treater
│   │   ├── reformer.py             CCR reformer — RON + H2
│   │   ├── isom.py                 Isomerization — DIH recycle
│   │   ├── amine.py                Amine unit — H2S removal
│   │   ├── sru.py                  Claus sulfur recovery
│   │   ├── sws.py                  Sour water stripper
│   │   ├── gas_plant.py            LPG/fuel gas separation
│   │   └── blending.py             Product blending + spec check
│   │
│   ├── solver/
│   │   ├── sequential.py           Sequential modular solver
│   │   ├── topology.py             Plant graph, execution order
│   │   ├── recycle.py              Wegstein convergence
│   │   ├── h2_balance.py           H2 network pre-solver
│   │   ├── economics.py            Revenue / COGS / margin
│   │   ├── emissions.py            CO2 / SO2 / NOx / flare
│   │   ├── blending_math.py        Octane indices, cetane
│   │   ├── lp_optimizer.py         scipy LP for product max
│   │   ├── nci_calculator.py       Nelson Complexity Index
│   │   └── spec_checker.py         BS-VI + Euro 6 compliance
│   │
│   └── api/
│       ├── routes.py               REST: POST/simulate, GET/crudes
│       ├── websocket.py            WS /live — push per unit
│       ├── schemas.py              Pydantic v2 models
│       └── main.py                 FastAPI app entry + CORS
│
├── frontend/                       React 18 + Vite + TypeScript
│   ├── pages/
│   │   ├── Dashboard.tsx           Full operator dashboard
│   │   ├── Plant3D.tsx             Full-screen 3D plant view
│   │   ├── UnitDetail.tsx          Per-unit cross-section + data
│   │   ├── Optimizer.tsx           LP optimisation interface
│   │   ├── CrudeManager.tsx        Crude library + blending
│   │   └── LearningCenter.tsx      Education mode + quiz
│   │
│   ├── components/
│   │   ├── ControlPanel.tsx        All sliders, toggles, crude picker
│   │   ├── Flowsheet.tsx           Animated SVG P&ID flowsheet
│   │   ├── KPICards.tsx            8 KPI cards with alarm states
│   │   ├── YieldChart.tsx          Live Recharts bar chart
│   │   ├── TrendChart.tsx          60-point scrolling time series
│   │   ├── TornadoChart.tsx        Sensitivity ranking bar chart
│   │   ├── SankeyEnergy.tsx        D3 energy flow Sankey diagram
│   │   ├── H2NetworkDiagram.tsx    H2 producers/consumers map
│   │   ├── StreamTable.tsx         Full stream property table
│   │   ├── AlarmConsole.tsx        Flashing alerts + history
│   │   ├── SensitivityBar.tsx      Plain-English delta display
│   │   ├── EconomicsPanel.tsx      Revenue/cost waterfall
│   │   ├── EmissionsTracker.tsx    CO2/SO2/NOx live gauges
│   │   ├── UnitDetailPanel.tsx     Operating conditions on click
│   │   ├── ScenarioManager.tsx     Save/load/compare scenarios
│   │   ├── CrudeBlender.tsx        Mix 2-4 crudes at ratio
│   │   └── PlaybackControls.tsx    Live mode play/pause/speed
│   │
│   ├── viz3d/
│   │   ├── Scene3D.tsx             R3F canvas + lighting
│   │   ├── CameraRig.tsx           OrbitControls + GSAP fly-to
│   │   ├── UnitMeshes.tsx          All 11 units as 3D primitives
│   │   ├── PipeSystem.tsx          TubeGeometry splines
│   │   ├── PipeParticles.tsx       Flow particles — speed=rate
│   │   ├── SteamFlare.tsx          Steam + flare particle systems
│   │   ├── HeatMapOverlay.tsx      Vertex colour temperature
│   │   ├── UnitLabels3D.tsx        Floating 3D KPI labels
│   │   └── sections/               Animated 2D cross-sections
│   │       ├── ADUSection.tsx      Boiling fractions rise
│   │       ├── FCCSection.tsx      Catalyst particle cycle
│   │       ├── HCUSection.tsx      H2 bubbles + quench
│   │       ├── ReformerSection.tsx 4 reactors + H2 evolution
│   │       ├── CokerSection.tsx    Drum fill/cut cycle
│   │       └── HXSection.tsx      Hot/cold stream animation
│   │
│   ├── stores/
│   │   ├── simStore.ts             Zustand: all sim state
│   │   ├── uiStore.ts              Zustand: view + selected unit
│   │   ├── alarmStore.ts           Active alarms + history
│   │   └── scenarioStore.ts        Saved scenarios
│   │
│   └── hooks/
│       ├── useSimWS.ts             WebSocket connection
│       ├── useSimCalc.ts           300ms debounce recalc
│       ├── useAlarms.ts            KPI monitoring + fire alarms
│       └── useLiveMode.ts          Continuous timestep loop
│
├── data/
│   ├── crudes/
│   │   ├── crudes.json             40+ crudes, full TBP curves
│   │   └── india_crudes.json       Bombay High, Ravva, Mangala
│   ├── prices/
│   │   ├── products.json           Price/crude ratios all products
│   │   └── differentials.json      Crude quality adjustments
│   ├── catalysts/
│   │   ├── fcc_kinetics.json       4-lump Arrhenius k-values
│   │   ├── reformer.json           Severity correlations
│   │   └── hdt_hds.json            HDS kinetic constants
│   ├── equipment/
│   │   ├── unit_specs.yaml         Capacity + design limits
│   │   └── alarm_limits.yaml       Soft/hard limits per unit
│   └── specs/
│       ├── product_specs.json      BS-VI + Euro 6 + JetA-1
│       ├── emissions.json          CO2/SO2/NOx factors
│       └── solver.yaml             Tolerance, max_iter, Wegstein_q
│
├── tests/
│   ├── test_stream.py
│   ├── test_cdu.py
│   ├── test_fcc.py
│   ├── test_h2_balance.py
│   ├── test_recycle.py
│   └── test_economics.py
│
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.frontend
├── requirements.txt
├── package.json
├── vite.config.ts
├── tailwind.config.js
└── .env.example
```

---

## SECTION 3 — COMPLETE MATHEMATICAL MODELS

### STREAM OBJECT (core/stream.py)
Five field groups — each unit reads inlets, writes new outlets. A unit NEVER mutates an inlet stream.

```python
identity:     id, name, from_unit, to_unit, active, phase
flow:         mass_flow(t/h), vol_flow(m³/h), T(°C), P(bar)
physical:     density(kg/m³), API, viscosity(cSt), enthalpy(kJ/kg)
composition:  gas_wt, lpg_wt, lt_naphtha_wt, hv_naphtha_wt,
              kero_wt, diesel_wt, vgo_wt, residue_wt
quality:      sulfur_wt(ppm), nitrogen_ppm, metals_ppm, H2_mol_pct
derived:      energy_flow(MW), watson_K, product_value($) [computed]
```

### DESALTER
```
salt_out = salt_in × (1 − 0.99)
brine_flow = feed × wash_water_ratio × 0.98
```

### PREHEAT TRAIN (HX network)
```
Q_i = U_i × A_i × LMTD_i
LMTD = (ΔT1 − ΔT2) / ln(ΔT1/ΔT2)
Fouling factor: U_fouled = U_clean × (1 − fouling_coeff × time)
T_crude_out = T_crude_in + Σ Q_i / (m_crude × Cp_crude)
```

### CDU — cut-point yield model
```
TBP curve from crudes.json → interpolate at each cut temperature
yield_i = TBP_cumulative(cut_T_i) − TBP_cumulative(cut_T_{i-1})
Apply API-dependent correction factor
Q_furnace = m_crude × Cp(T) × (T_furnace − T_preheat_out)
Reflux effect: separation sharpness = f(reflux_ratio)
```

### VDU
```
T_effective = T_atmospheric × (P_vacuum/760)^0.38   [Cox chart]
Same yield model as CDU applied at pressure-corrected temperatures
Steam ejector duty = f(vacuum_level, vapor_load)
```

### FCC — 4-lump kinetic model (Weekman & Nace)
Lumps: VGO(A) → Gasoline(B) + LCO/HCO(C) + Gas(D) + Coke(E)

```
dC_A/dθ = −(k1+k2+k3) × C_A² × φ
dC_B/dθ = k1×C_A² − k4×C_B × φ
dC_C/dθ = k2×C_A² × φ
dC_D/dθ = k3×C_A² + k4×C_B × φ
φ = catalyst deactivation = exp(−α × C_coke)
k_i = k_i0 × exp(−Ea_i / RT)   [Arrhenius]
Regenerator: C_coke_regen = C_coke_spent × exp(−k_burn × t_regen)
Air_required = C_coke_burned × 3.67 / 0.23   [stoichiometry]
CO_boiler_steam = Q_fluegas × η_boiler / λ_steam
```

### HYDROCRACKER — 2-stage
```
Stage 1 (HDS/HDN):  S_out = [S_in^(1-n) − (1-n)×k_HDS×τ]^(1/(1-n))
Stage 2 (cracking): X = 1 − exp(−k_hcu × (P_H2/P_ref)^0.5 × (T/T_ref)^2 / LHSV)
Product split at conversion X:
  naphtha = 0.20×X, jet = 0.35×X, diesel = 0.40×X, UCO = 1−X
H2_chemical = Δ(H/C_ratio) × feed × M_H2 / M_HC
H2_total = H2_chemical + H2_solubility_losses + H2_purge
```

### DELAYED COKER
```
coke_yield = 1.6 × Conradson_carbon_residue   [Bauge correlation]
liquid_yield = 1 − coke_yield − gas_yield
gas_yield = 0.08 + 0.12×(T_furnace−490)/20
Naphtha:LCGO:HCGO = 12:18:25 wt% (calibrated against feed type)
Drum cycle time = 16h fill + 2h steam + 6h quench + 6h cut = 30h
```

### CCR REFORMER
```
severity = (T_reactor − 490) / 50 + (10.5 − P_bar) / 10
RON = 86 + 14 × severity − 2 × (1 − naphthene_content_wt)
reformate_yield_vol = 0.88 − 0.06×severity
H2_yield_wt = 0.024 + 0.010×severity
H2_yield_Nm3h = H2_yield_wt × feed_t_h × 1000 / 2.016 × 22.4
```

### HYDROTREATERS (NHT, DHT, Kero)
```
HDS kinetics: S_out = [S_in^(1-n) − (1-n) × k_HDS × τ]^(1/(1-n))
  n = 1.5 (typical), τ = V_cat / vol_flow
  k_HDS = k0_HDS × exp(−Ea_HDS/RT) × (P_H2/P_ref)^0.5
HDN kinetics: N_out = N_in × exp(−k_HDN × τ)
H2_consumed = (S_in−S_out) × 0.03 + (N_in−N_out) × 0.05 [approx]
```

### ISOMERIZATION
```
RON_out = RON_feed + (RON_equilibrium − RON_feed) × (1 − exp(−k_isom×τ))
RON_equilibrium = f(T) = 88 + 8 × exp(−(T−150)/30)
DIH recycle: n-hexane fraction separated and recycled back
H2_net ≈ 0 (consumed in saturation = produced in ring-opening)
```

### AMINE UNIT
```
H2S_absorbed = feed_H2S × (1 − exp(−k_abs × amine_rate/gas_rate))
Lean_amine_loading = 0.02 mol/mol (target)
Rich_amine_loading = 0.40−0.45 mol/mol
Regenerator_duty = rich_loading × amine_circ × ΔH_desorption
```

### SULFUR RECOVERY (Claus)
```
Stage 1 thermal: 2H2S + 3O2 → 2SO2 + 2H2O  (T=1200-1400°C)
Stage 2 catalytic: 2H2S + SO2 → 3S + 2H2O  (T=200-300°C)
Overall recovery = 95% (2-stage Claus) + 4.5% (TGTU) = 99.5%
Sulfur_produced = H2S_feed × 32/34 × recovery
```

### ECONOMICS ENGINE
```
Revenue = Σ product_flow_bbl × product_price[product]
Crude_cost = feed_bbl × (benchmark_price + quality_differential)
Energy_cost = fuel_gas_GJ × fuel_price + electricity_kWh × e_price
H2_import_cost = max(0, H2_deficit_t × 800)  [$800/t import price]
Variable_opex = feed_t × 3.5  [$/t proxy including catalysts, chemicals]
Gross_margin = (Revenue − Crude_cost) / feed_bbl
Net_margin = (Revenue − Crude_cost − Energy − H2_import − Variable_opex) / feed_bbl
```

### EMISSIONS ENGINE
```
CO2 = Σ (fuel_gas_GJ × 56.1 + flare_GJ × 75.0)  [kgCO2/GJ factors]
SO2 = sulfur_in_fuel_burned × 2.0  [stoichiometry]
NOx = furnace_duty_GJ × 0.05  [generic factor]
FCC_regenerator_CO2 = coke_burned × 3.67  [C→CO2]
```

### NCI CALCULATOR
```
NCI = Σ (unit_capacity/crude_capacity × complexity_factor)
Complexity factors:
  CDU=1.0, VDU=2.0, FCC=4.0, HCU=6.0, Reformer=5.0,
  Coker=4.5, Isomerization=5.0, HDS=3.0, SRU=1.0, H2=5.0
```

---

## SECTION 4 — SOLVER EXECUTION ORDER

### PASS 1 (forward, no recycles):
1. Crude characterisation → TBP pseudocomponents
2. Desalter
3. Preheat train
4. CDU
5. Gas plant (CDU overhead)
6. VDU (from CDU AR)
7. **PRE-STEP: H2 balance solve**
   - Reformer H2 production estimate
   - All consumer requirements
   - Net balance → flag deficit/surplus
8. FCC (HGO + HVGO feed)
9. Coker (VR feed, if active)
10. HCU (LVGO + partial HVGO feed)
11. NHT (straight-run + coker naphtha)
12. CCR Reformer (clean naphtha)
13. Kero hydrotreater
14. DHT (SR diesel + LCO + CKGO)
15. Isomerization (light naphtha)
16. Amine unit (all sour gas streams)
17. SRU (H2S from amine)
18. Sour water stripper
19. Product blending + spec check
20. Economics + emissions calculation

### RECYCLE CONVERGENCE (Wegstein):
```
Tear streams: HCU unconverted oil → HCU inlet
Guess initial: UCO = 0
After each pass: update UCO composition from HCU outlet
Convergence criterion: |UCO_new − UCO_old| / UCO_old < 1e-4
Typically converges in 3–6 iterations
Wegstein acceleration: x_new = x_old + q*(x_calc − x_old)
  where q = −0.5 to 0 (damping to prevent oscillation)
```

### WebSocket streaming:
After each unit completes → push partial result to frontend. Frontend updates that unit's display immediately. Full convergence not required before user sees data.

---

## SECTION 5 — ALARM SYSTEM

Two alarm levels for every monitored variable:
- **SOFT (warning)** → unit card pulses amber, entry in AlarmConsole
- **HARD (alarm)** → unit card pulses red, banner at top of screen

| Unit | Alarm Conditions |
|------|------------------|
| CDU | Tmax=380°C, Pmax=3 bar, reflux_min=1.2, flood_max=85% |
| FCC | Riser_Tmax=560°C, Regen_Tmax=760°C, CO_fluegas_max=500ppm |
| HCU | Reactor_Tmax=430°C (RUNAWAY RISK), Pmax=200bar, H2_purity_min=85% |
| DCU | Furnace_Tmax=515°C, Drum_P_max=3.5bar |
| Reformer | Tmax=540°C, H2HC_min=2.5, chloride_max=1ppm |
| DHT | Tmax=400°C, S_product_max=12ppm (breach of BS-VI) |
| H2_network | deficit > 0 → alarm with import cost quantified |
| Margin | negative net margin → alarm with root cause analysis |

---

## SECTION 6 — 3D PLANT VIEW SPECIFICATION

**Library:** Three.js r155 via React-Three-Fiber + Drei helpers  
**Layout:** Isometric top-down plant, units at realistic relative positions

### UNIT 3D GEOMETRIES (Three.js primitives only — no GLTF files):
| Unit | Geometry |
|------|----------|
| CDU/VDU columns | CylinderGeometry(r=2, h=50) + tray rings |
| FCC riser | Thin CylinderGeometry(r=0.8, h=35) + sphere regenerator |
| HCU reactors | Squat CylinderGeometry(r=3, h=12), 2 vessels |
| Reformer reactors | 4 × CylinderGeometry stacked vertically |
| Coker drums | 2 × CylinderGeometry(r=4, h=28) side by side |
| Furnaces | BoxGeometry with emissive firebox face |
| Heat exchangers | CylinderGeometry(r=1, h=6) horizontal bundle |
| Storage tanks | CylinderGeometry(r=8, h=10) flat |
| Gas plant | BoxGeometry cluster of small vessels |
| Flare stack | TubeGeometry path (thin, very tall) |

### PIPE SYSTEM (TubeGeometry along CatmullRomCurve3 splines):
- **Thickness:** proportional to sqrt(mass_flow) — visual scaling
- **Colour:** amber = hot HC, sky-blue = cold/water, green = hydrogen, purple = LPG/gas, gray = residue
- **Particles:** PointsMaterial along tube at speed ∝ velocity
- **Update:** resize + recolour every simulation tick

### PARTICLES & ATMOSPHERIC EFFECTS:
- **Steam:** PointsMaterial(white, size=0.2), drift upward, emitted from furnace stacks, intensity ∝ duty
- **Flare:** ConeGeometry + PointsMaterial halo, orange→yellow, size ∝ flare load
- **FCC catalyst:** Small red spheres cycling riser→cyclone→regenerator
- **Heat glow:** emissiveIntensity on reactor mesh ∝ temperature, amber ramp from cold(0.0) to maximum(0.8)

### CAMERA SYSTEM:
- **Default:** OrbitControls, enableDamping=true, maxPolarAngle=PI/2
- **Unit click:** Raycaster → identify mesh → GSAP tween camera to close-up position of that unit, 1.2s ease-in-out
- **360 tour:** Animated orbit around full plant at mid-height
- **WebXR:** Session request for VR headset (Phase 6)

### HEAT MAP TOGGLE:
Button overlays vertex colour on all meshes. Colour ramp: #3B8BD4(cold) → #EF9F27(warm) → #E24B4A(hot). Values: stream temperature at each unit inlet. Updates every simulation tick via uniforms.

### INTERACTION:
- **Click** → Raycaster → open UnitDetailPanel in 2D overlay
- **Hover** → tooltip: unit name + T(°C) + % loading
- **Right-click** → context menu: Inspect stream / View cross-section
- **Double-click** → fly camera inside unit (cross-section mode)

---

## SECTION 7 — ANIMATED UNIT CROSS-SECTION SPECIFICATIONS

All cross-sections are React SVG components driven by simulation state props. Animations use CSS @keyframes wrapped in prefers-reduced-motion.

### ADU CROSS-SECTION:
- Shell: tall rect, temperature gradient blue(top)→amber(bottom)
- Trays: 8 horizontal lines at proportional heights
- Products: labels float from each tray draw-off point
- Vapour arrows: animated upward movement inside column
- Reflux: animated down-flow on left side, speed ∝ reflux ratio
- Feed: animated arrow entering at flash zone (mid-column)
- Live: tray positions and flow rates update every tick

### FCC CROSS-SECTION:
- Riser: tall thin rect, catalyst particles shoot upward
- Cyclone: circular separator at top, swirling animation
- Reactor vessel: wide rect at top
- Stripper: steam rising animation in lower reactor
- Standpipe: catalyst flowing down left side
- Regenerator: oval beside riser, orange glow intensity ∝ temp
- Coke burn: small flame indicators inside regenerator
- Air feed: animated arrow entering regenerator bottom
- All annotated with live numbers

### HCU CROSS-SECTION:
- Two reactor vessels (Stage 1 + Stage 2)
- Thick walls drawn (high-pressure visual cue)
- Catalyst beds: dotted fill, darkens over time (deactivation)
- H2 bubbles: animated rising through each bed
- Quench streams: cold H2 animated between beds
- Temperature zones: horizontal bands amber→red
- Inter-heater: flame icon between vessels
- Recycle loop: UCO arrow looping back to reactor inlet

### CCR REFORMER CROSS-SECTION:
- 4 reactor drums in decreasing temperature gradient
- Each drum: dotted catalyst fill, endothermic → temp drops right→left
- Inter-heaters: flame icons between drums
- H2 liberation: small green bubbles leaving each drum
- Severity slider: moves temperature profile up/down
- Product RON readout updates live

### COKER CROSS-SECTION:
- Two drums side by side, one filling (amber) one cutting (gray)
- Cycle animation: fill level rising in active drum
- Steam phase: white vapor animation in cooling drum
- Water jet: blue animated stream in cutting drum
- Coke pile: gray accumulating at drum bottom
- Furnace: flames + feed entering both drums
- Clock showing current cycle position

### HEAT EXCHANGER CROSS-SECTION:
- Bundle of tubes inside shell
- Hot fluid: amber flowing one direction through shell
- Cold fluid: blue flowing opposite direction through tubes
- Temperature profile: gradient along length
- Fouling indicator: deposits building on tube walls over time
- U value display: decreasing with fouling

---

## SECTION 8 — LIVE SIMULATION MODE

The plant "breathes" continuously. `useLiveMode.ts` runs a setInterval tick at configurable speed.

### At each tick:
- Apply any active perturbation (crude switch, fouling event)
- Run full simulation pass
- Push results via WebSocket
- Append one point to all trend charts (60-point circular buffer)
- Check all alarm conditions
- Update 3D particle speeds and heat map intensities

### PLAYBACK CONTROLS (bottom strip):
▶ Play ⏸ Pause ⏩ ×2 ×5 ×10 ⏮ Reset 📷 Snapshot

Speed 1x = 1 sim-second per real second  
Speed 10x = 10 sim-seconds per real second

### PRE-SCRIPTED SCENARIOS (for teaching):
- **"Crude switch"** — switch Arab Light to Maya Heavy over 10 min
- **"H2 deficit"** — gradually reduce reformer severity until H2 alarm
- **"FCC runaway"** — step-increase riser temp, watch alarms cascade
- **"Fouling event"** — HX fouling reduces preheat, furnace works harder
- **"Equipment failure"** — toggle FCC offline, watch rerouting

### SENSITIVITY PANEL (updates every tick):
Shows: *"Last change: API 33→27 caused margin −$1.8/bbl, H2 deficit grew from 0 to 14 t/d, Gasoline yield fell 3.2 wt%"*

Always in plain English, never just numbers.

---

## SECTION 9 — DATA SPECIFICATION

### CRUDE LIBRARY (40+ crudes):
Each entry contains:
```json
{
  "name": "string",
  "country": "string",
  "API": "float",
  "sulfur_wt": "float",
  "TAN": "float",
  "salt_PTB": "float",
  "viscosity_40c": "float",
  "viscosity_100c": "float",
  "pour_point": "float",
  "wax_wt": "float",
  "metals_ppm": {"Ni": "float", "V": "float", "Fe": "float"},
  "TBP_curve": [{"T_celsius": "float", "cumulative_vol_pct": "float"}],
  "fractions": {
    "naphtha": {"density": "float", "sulfur": "float", "RON": "float"},
    "kero": {...},
    "diesel": {...}
  },
  "benchmark": "Dubai | Brent | WTI",
  "differential_per_bbl": "float"
}
```

### INDIA CRUDE BASKET (primary focus):
Arab Light, Arab Heavy, Iraqi Basra Light, Iranian Light, Russian Urals, Russian ESPO, Nigerian Bonny Light, **Bombay High (India)**, **Ravva (India)**, **Mangala (India)**

### PRODUCT PRICE RATIOS (vs crude benchmark):
```
gasoline: 1.18, diesel: 1.14, atf: 1.15, lpg: 0.72,
naphtha: 0.85, fuel_oil: 0.60, sulfur: 40 $/t, coke: 35 $/t,
reformate: 1.22, isomerate: 0.98, h2: 800 $/t (import)
```

### INDIA-SPECIFIC PRODUCT SPECS (BS-VI 2020):
| Product | Specifications |
|---------|---------------|
| Petrol | RON ≥ 91, S ≤ 10 ppm, benzene ≤ 1.0%, aromatics ≤ 35% |
| Diesel | cetane ≥ 51, S ≤ 10 ppm, density 820-845, visc 2.0-4.5 |
| ATF | freeze ≤ -47°C, S ≤ 3000 ppm, aromatics ≤ 25%, JFTOT pass |
| LPG | H2S nil, VP ≤ 1380 kPa at 65°C, C3 ≥ 95% (propane grade) |

### INDIA REFINERY BENCHMARKS:
| Refinery | Capacity | NCI | Operator |
|----------|----------|-----|----------|
| Jamnagar R1 | 33 MMTPA | 21.1 | Reliance (world's most complex) |
| Panipat | 15 MMTPA | 10.3 | IOCL |
| Kochi | 15.5 MMTPA | 9.8 | BPCL |
| Mumbai | 12 MMTPA | 10.1 | BPCL |
| Visakha | 8.33 MMTPA | 9.1 | HPCL |

---

## SECTION 10 — DESIGN LANGUAGE

**Aesthetic:** Industrial DCS/HMI control room. Dark background. Feels like a real operator interface, not a web app.

### COLOURS:
```css
--bg:           #0a0c10   (near black)
--bg-surface:   #0f1218
--bg-panel:     #1a2030
--border:       #2a3548
--hot:          #f59e0b   (amber — hot streams, temperature)
--cold:         #38bdf8   (sky blue — cold streams, water)
--h2:           #34d399   (green — hydrogen streams)
--danger:       #f87171   (red — alarms, violations)
--warning:      #fb923c   (orange — soft alarms)
--text:         #e2e8f0
--muted:        #64748b
```

### STREAM COLOURS (consistent 2D ↔ 3D):
| Stream Type | Colour |
|-------------|--------|
| Hot hydrocarbon | amber |
| Cold/water | sky-blue |
| H2 | green |
| LPG/gas | purple |
| Residue | gray |
| Recycle | red-dash |

### TYPOGRAPHY:
- **Display:** Barlow Condensed 900 — unit names, KPI values
- **Body:** Barlow 300/400 — labels, descriptions
- **Mono:** Share Tech Mono — live values, timestamps, stream data

### KPI CARDS:
- Dark surface, 3px accent bar left in stream colour
- Muted 10px monospace label, 28px Barlow Condensed value
- Pulse animation on update tick
- Red border + pulse on alarm breach

### FLOWSHEET PIPE ANIMATION:
- Stroke-dasharray + stroke-dashoffset CSS animation
- Speed ∝ flow rate, direction follows process flow
- Width ∝ mass flow (thin=low, thick=high)
- Colour transitions: cool→hot as temperature increases

---

## SECTION 11 — ADDITIONAL FEATURES (BEYOND CORE)

### HIGH PRIORITY (Phase 4-5):
1. **AI co-pilot** — natural language commands ("maximise diesel") — Backend: call LP optimiser, adjust sliders, explain changes
2. **Crude blend mode** — mix 2-4 crudes at configurable ratios, compute blended TBP by linear interpolation
3. **Scenario save/load** — named snapshots with full sim state
4. **Before/after comparison** — split-screen two simulation states
5. **Tornado chart** — rank sliders by margin sensitivity
6. **Breakeven calculator** — what crude price makes margin = 0?
7. **Turnaround mode** — toggle any unit offline, see revenue impact
8. **Seasonal mode** — summer/winter/monsoon demand targets shift
9. **Crude ranking tool** — auto-rank all 40 crudes by today's margin
10. **PDF report generator** — full simulation report export

### MEDIUM PRIORITY (Phase 5-6):
11. Mobile operator view — simplified KPI layout for phones
12. Carbon accounting — CO2 intensity per barrel of each product
13. Equipment sizing — column diameter from V-L flooding calc
14. Catalyst deactivation — activity decreases over time in live mode
15. HX fouling accumulation — U value drops, energy cost rises
16. Refinery-to-petrochemicals — BTX extraction, propylene recovery

### ADVANCED (Phase 6-7):
17. WebXR / VR mode — walk through plant in browser with Quest 3
18. Real plant sync — upload DCS CSV to anchor sim to real plant
19. Multi-user collaboration — two engineers in same session
20. Live crude price feed — Brent/WTI/Dubai API integration
21. HAZOP-lite — introduce fault scenarios for operator training
22. AI quiz mode — tests understanding based on current sim state

---

## SECTION 12 — BUILD ORDER

### WEEK 1:
- `stream.py` · `base_unit.py` · `desalter` · `cdu` · `vdu`
- `crudes.json` (Arab Light TBP) · `POST /simulate` endpoint
- Basic React dashboard — `ControlPanel` + `KPICards`

### WEEK 2:
- FCC 4-lump model · `coker` · Wegstein recycle solver
- H2 balance pre-solver · `economics.py`
- Animated SVG flowsheet · WebSocket streaming

### WEEK 3:
- NHT · DHT · `kero_ht` · CCR reformer · `isomerization`
- All 40+ crudes in database · product spec checker
- `YieldChart` · `TrendChart` · `AlarmConsole`

### WEEK 4:
- Three.js 3D scene · all unit meshes
- Pipe particle system · OrbitControls + fly-to-unit
- Heat map overlay · unit labels

### WEEK 5:
- ADU + FCC cross-section animations
- HCU + reformer cross-sections
- Coker + HX cross-sections
- Live mode `useLiveMode.ts` + playback controls

### WEEK 6:
- LP optimiser · tornado chart · sensitivity panel
- Scenario save/load · crude blend mode
- `SensitivityBar` plain-English deltas
- Full emissions tracker + BS-VI compliance checker

### WEEK 7:
- Mobile layout · PDF report · AI co-pilot integration
- India-specific data: IOCL/BPCL/HPCL benchmarks
- Learning center + guided tours
- Docker Compose deployment with nginx

---

## KEY ARCHITECTURAL INSIGHTS

### The Preheat Train (`preheat_train.py`)
Deserves its own file because it is the hidden energy hero — without it the furnace duty numbers are wildly wrong, and it's also where fouling accumulation lives, which is one of the most interesting live-mode teaching features.

### The Topology Graph (`topology.py`)
The piece that makes the system truly dynamic rather than hardcoded. It stores which units connect to which streams, computes the correct execution order automatically, and identifies recycle tears — so adding a new unit requires only registering it in the graph, not rewriting the solver.

### The Cross-Section Animations
Arguably the feature that will make ChemRAG visually unforgettable. The FCC catalyst particle cycle, the coker drum fill-and-cut animation, and the reformer with four declining temperature drums are things no commercial simulator shows to students. That is the unique value.

---

**END OF BRIEF — TOTAL: ~80 files, 7 weeks, 7 phases**
