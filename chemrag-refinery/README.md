# ChemRAG Refinery Simulator

**Complete AI-Powered Digital Twin of a Crude Oil Refinery**

## 🏭 Project Overview

ChemRAG is a free, open-source, full-stack digital twin simulation of a complete crude oil refinery. Pick a crude, set operating conditions, and watch the entire plant recalculate in real-time with interconnected units causing realistic domino effects.

## ✨ Key Features

- **Real-time Simulation**: Change any parameter and see effects cascade through all downstream units
- **Three Views**: 2D Dashboard, 3D Plant View, Unit Cross-Sections
- **India-First**: BS-VI specs, Indian crudes (Bombay High, Ravva, Mangala), IOCL/BPCL/HPCL benchmarks
- **AI Co-pilot**: Plain English explanations of every result
- **Educational Mode**: Guided tours and exercises

## 📁 Project Structure

```
chemrag-refinery/
├── backend/                 # Python 3.11 simulation engine
│   ├── core/               # Core data models
│   │   ├── stream.py       # Stream dataclass ✓
│   │   └── base_unit.py    # Abstract unit interface ✓
│   ├── units/              # Process unit models
│   │   ├── desalter.py     # Electrostatic desalter ✓
│   │   ├── cdu.py          # Atmospheric distillation ✓
│   │   ├── vdu.py          # Vacuum distillation ✓
│   │   └── fcc.py          # FCC 4-lump kinetics ✓
│   └── solver/             # Simulation solvers
│       ├── topology.py     # Plant graph ✓
│       └── economics.py    # Revenue/margin calc ✓
├── frontend/               # React 18 + Vite + TypeScript
├── data/                   # Crude library, prices, specs
│   └── crudes/crudes.json  # 10+ crudes with TBP ✓
└── tests/                  # Unit tests
```

## 🚀 Quick Start

### Backend Setup
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn api.main:app --reload
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

## 🧮 Mathematical Models Implemented

### Units Completed:
- **Desalter**: Salt/water removal with electrostatic coalescence
- **CDU**: TBP curve interpolation with cut-point yields
- **VDU**: Cox chart vacuum corrections
- **FCC**: 4-lump Weekman-Nace kinetics with catalyst deactivation

### Coming Soon:
- Hydrocracker (2-stage)
- Delayed Coker
- CCR Reformer
- Hydrotreaters (NHT, DHT, Kero)
- Isomerization
- Amine + SRU

## 📊 Economics Engine

Calculates:
- Product revenue (gasoline, diesel, jet, LPG)
- Crude costs with quality differentials
- Energy costs (furnace + electricity)
- H₂ import costs
- Gross/net margins per barrel

## 🎨 Design Language

Industrial DCS/HMI aesthetic:
- Dark background (#0a0c10)
- Amber for hot streams, sky-blue for cold
- Barlow Condensed for KPIs, Share Tech Mono for values

## 📈 Build Progress

**Week 1-2**: Core infrastructure ✓
- Stream dataclass
- Base unit model
- CDU/VDU/FCC models
- Topology solver
- Economics engine

**Week 3-4**: Remaining units + Frontend
**Week 5-6**: 3D visualization + animations
**Week 7**: Advanced features + deployment

## 🇮🇳 India-Specific Data

Crudes included:
- Bombay High (API 38.5, S 3500 ppm)
- Ravva (API 42.0, S 1200 ppm)
- Mangala (API 28.5, S 2800 ppm)

Product specs (BS-VI):
- Petrol: RON ≥ 91, S ≤ 10 ppm
- Diesel: Cetane ≥ 51, S ≤ 10 ppm

## 📄 License

MIT License - Free for educational and commercial use

## 👥 Contributing

This is an educational project. Contributions welcome!
