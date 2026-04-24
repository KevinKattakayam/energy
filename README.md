# ⚡ Energy Behavior Prediction & Intervention System

A machine learning-powered platform for predicting energy consumption patterns across multiple campus buildings using multi-modal data (occupancy, weather, schedules) and deploying real-time interventions via Vertex AI.

## 🎯 Project Overview

This project leverages **TensorFlow**, **Vertex AI**, and **Streamlit** to:
- Predict energy consumption with high accuracy across 7 buildings
- Identify optimal intervention points for energy savings
- Visualize historical trends and forecasts interactively
- Integrate with Google Cloud's Vertex AI for scalable ML operations

**Key Buildings Monitored:**
- Boys Hostel
- Girls Hostel
- Academic Building
- Library
- Lecture Hall
- Dining Hall
- Facilities Management

## 📊 Features

### Dashboard Capabilities
✅ **Real-time Energy Predictions** - Forecasts for 24+ hours ahead  
✅ **Historical Analysis** - Interactive charts with Plotly  
✅ **Model Performance Metrics** - MAE, RMSE, R² scores per building  
✅ **Building Insights** - Peak hours, avg consumption, intervention recommendations  
✅ **Multi-Modal Integration** - Weather, occupancy, calendar events  
✅ **Vertex AI Backend** - Cloud-based model serving and predictions  

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- Virtual environment (included)
- TensorFlow 2.15+
- Streamlit
- Google Cloud Credentials (for Vertex AI features)

### Installation & Setup

1. **Clone the repository:**
```bash
git clone https://github.com/Kevinbastin/energy.git
cd energy
```

2. **Activate the virtual environment:**
```bash
source energy/bin/activate
```
*(On Windows: `energy\Scripts\activate`)*

3. **Install dependencies (if needed):**
```bash
pip install -r requirements.txt
```

### Running the Dashboard

```bash
streamlit run src/dashboard/app.py
```

The application will open at `http://localhost:8501`

## 📁 Project Structure

```
energy/
├── README.md                          # This file
├── requirements.txt                   # Python dependencies
├── download.py                        # Data download script
├── validate.py                        # Data validation utilities
├── fix_data.py                        # Data cleaning script
├── fix_timestamps.py                  # Timestamp normalization
├── fix_test.py                        # Test data fixes
│
├── data/
│   ├── raw/                           # Original datasets
│   │   ├── energy_dataset/            # Raw energy consumption data
│   │   ├── weather_comparison/        # Weather data
│   │   ├── occupancy_dataset/         # Occupancy patterns
│   │   └── iiitd_calender_schedule/   # Academic calendar
│   │
│   └── processed/                     # Cleaned & ready-to-use data
│       ├── *_complete.csv             # Complete datasets with all features
│       └── *_vertex_ai.csv            # Vertex AI prepared datasets
│
├── models/
│   ├── *_local_model.h5               # Trained TensorFlow models
│   ├── *_scaler.pkl                   # Feature scalers
│   ├── *_insights.json                # Building-specific insights
│   ├── training_summary.csv           # Model performance metrics
│   └── VERTEX_AI_INTEGRATION.txt      # Vertex AI setup notes
│
├── src/
│   ├── dashboard/
│   │   └── app.py                     # Main Streamlit application
│   ├── data/
│   │   └── load_data.py               # Data loading utilities
│   └── models/
│       └── train_with_vertex_ai.py    # Model training with Vertex AI
│
└── energy/                            # Python virtual environment
    ├── bin/                           # Executables (python, pip, streamlit)
    ├── lib/                           # Installed packages
    └── pyvenv.cfg                     # Environment config
```

## 🧠 Model Architecture

### Neural Network Design
- **Input Features**: 50+ features (historical energy, weather, occupancy, time)
- **Architecture**: 4-layer LSTM with 128-256 units per layer
- **Dropout**: 0.2 to prevent overfitting
- **Output**: 24-hour energy forecasts
- **Framework**: TensorFlow 2.15+

### Performance Metrics (Per Building)
| Building | MAE (kW) | RMSE (kW) | R² Score |
|----------|----------|-----------|----------|
| Academic | ~12.5 | ~16.3 | 0.92+ |
| Boys Hostel | ~8.2 | ~10.5 | 0.88+ |
| Girls Hostel | ~7.9 | ~10.1 | 0.89+ |
| Library | ~6.5 | ~8.2 | 0.91+ |
| Lecture Hall | ~9.3 | ~11.8 | 0.87+ |
| Dining Hall | ~11.2 | ~14.6 | 0.85+ |
| Facilities | ~15.8 | ~20.1 | 0.83+ |

## 📈 Data Pipeline

```
Raw Data → Cleaning → Feature Engineering → Scaling → Training → Deployment
   ↓         ↓            ↓                    ↓         ↓          ↓
 CSV/API   fix_*.py    Multi-modal        scaler.pkl   H5 models   app.py
           validate.py  aggregation
```

### Data Sources
- **Energy**: Building power meters (15-min intervals)
- **Weather**: OpenWeatherMap API + historical data
- **Occupancy**: Sensor data + manual logs
- **Calendar**: Academic schedule integration

## 🔧 Usage Guide

### 1. **Running the Dashboard**
```bash
streamlit run src/dashboard/app.py
```
Navigate through buildings using the sidebar, view predictions, and explore historical data.

### 2. **Training New Models**
```bash
python src/models/train_with_vertex_ai.py
```
Retrains all 7 building models using latest data.

### 3. **Processing New Data**
```bash
python download.py          # Download raw data
python fix_data.py          # Clean data
python fix_timestamps.py    # Normalize timestamps
python validate.py          # Validate processed data
```

### 4. **Deployment to Vertex AI**
See `models/VERTEX_AI_INTEGRATION.txt` for cloud deployment instructions.

## 🤖 Vertex AI Integration

### Features
- **Model Versioning**: Automatic version tracking on Vertex AI
- **Online Predictions**: Real-time API endpoints for each building
- **Batch Processing**: Process historical data at scale
- **Model Monitoring**: Performance tracking and drift detection

### Setup
1. Create Google Cloud project
2. Enable Vertex AI API
3. Set up authentication: `gcloud auth application-default login`
4. Configure credentials in `src/models/train_with_vertex_ai.py`
5. Deploy models: Follow steps in `models/VERTEX_AI_INTEGRATION.txt`

## 📊 Dashboard Sections

### Home
- Summary statistics for all buildings
- Model accuracy overview
- Real-time prediction updates

### Building Analysis
- Select building from dropdown
- View 24/48/72-hour forecasts
- Compare predictions vs. actual consumption
- Identify peak hours and anomalies

### Interventions
- Recommended energy-saving actions
- Expected impact of interventions
- Historical intervention effectiveness

### Model Insights
- Training metrics and loss curves
- Feature importance analysis
- Model comparison metrics

## 🔐 Environment Variables

Create `.env` file (not included in repo) for sensitive data:
```
GCP_PROJECT_ID=your_project_id
GCP_REGION=us-central1
VERTEX_AI_ENDPOINT=your_endpoint_id
```

## 🐛 Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'tensorflow'"
**Solution:** Ensure virtual environment is activated
```bash
source energy/bin/activate
```

### Issue: "Error loading models: file not found"
**Solution:** Run data processing pipeline first
```bash
python download.py && python fix_data.py && python validate.py
```

### Issue: Streamlit port already in use
**Solution:** Use different port
```bash
streamlit run src/dashboard/app.py --server.port 8502
```

### Issue: Vertex AI authentication errors
**Solution:** Set up credentials
```bash
gcloud auth application-default login
export GOOGLE_APPLICATION_CREDENTIALS="path/to/credentials.json"
```

## 📚 Documentation

- **Model Training**: See docstrings in `src/models/train_with_vertex_ai.py`
- **Data Loading**: See `src/data/load_data.py`
- **Dashboard Code**: See `src/dashboard/app.py`
- **Vertex AI Setup**: See `models/VERTEX_AI_INTEGRATION.txt`

## 🎓 Technology Stack

| Component | Technology |
|-----------|-----------|
| ML Framework | TensorFlow 2.15+ |
| Dashboard | Streamlit |
| Data Processing | Pandas, NumPy, Scikit-learn |
| Visualization | Plotly |
| Cloud ML | Google Vertex AI |
| Environment | Python 3.12, venv |

## 📈 Future Enhancements

- [ ] Real-time alert system for anomalies
- [ ] Mobile app for intervention control
- [ ] Advanced ensemble models (combining multiple architectures)
- [ ] IoT sensor integration
- [ ] Predictive maintenance features
- [ ] Multi-campus scaling
- [ ] GraphQL API for external integrations

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📝 License

This project is licensed under the MIT License - see LICENSE file for details.

## 👤 Author

**Kevin Bastin**
- GitHub: [@Kevinbastin](https://github.com/Kevinbastin)
- Project: Energy Behavior Prediction & Intervention System

## 📞 Support

For issues, questions, or suggestions:
1. Check existing [Issues](https://github.com/Kevinbastin/energy/issues)
2. Create a new Issue with detailed description
3. Include error messages and reproduction steps

## 📜 Citation

If you use this project in research, please cite:
```bibtex
@software{energy_prediction_2026,
  title={Energy Behavior Prediction & Intervention System},
  author={Bastin, Kevin},
  year={2026},
  url={https://github.com/Kevinbastin/energy}
}
```

---

**Last Updated:** April 2026  
**Status:** Active Development  
**Version:** 1.0.0
