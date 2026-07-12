# 🌍 AeroCast – AI-Powered Air Quality Forecasting System

AeroCast is an intelligent **Django-based Air Quality Monitoring and Forecasting System** that predicts future pollution levels using Machine Learning and provides users with real-time environmental insights, health precautions, and automated email alerts.

The application combines historical air quality data, weather information, and location-based services to help users understand air pollution trends and make informed decisions.

---

## ✨ Features

* 🌎 Location-based Air Quality Monitoring
* 🤖 Machine Learning-based Pollution Forecasting
* 📊 Interactive Dashboard with Pollution Analytics
* 📈 Historical Air Quality Trend Visualization
* 📍 Automatic Location Detection using Geolocation
* 🌤 Weather Information Integration
* ⚠ Air Quality Category Detection (Good, Moderate, Poor, etc.)
* 💡 Personalized Health Precautions
* 📧 Email Alerts for High Pollution Levels
* 🔐 User Authentication System
* 📱 Responsive User Interface

---

## 🛠 Tech Stack

### Backend

* Django
* Python

### Machine Learning

* TensorFlow / Keras
* Scikit-learn
* NumPy
* Pandas
* Joblib

### Frontend

* HTML
* CSS
* Bootstrap
* JavaScript

### Database

* SQLite

### APIs & Libraries

* OpenWeather API
* Geopy
* Requests

---

## 📂 Project Structure

```text
AeroCast/
│── manage.py
│── requirements.txt
│── .env
│── db.sqlite3
│
├── AirQuality/
├── Prediction/
├── Templates/
├── Static/
├── Models/
└── Media/
```

---

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/your-username/AeroCast.git
cd AeroCast
```

### 2. Create a virtual environment

**Windows**

```bash
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root and add the required configuration values such as:

```env
SECRET_KEY=your_secret_key

EMAIL_HOST_USER=your_email
EMAIL_HOST_PASSWORD=your_password

OPENWEATHER_API_KEY=your_api_key
```

---

### 5. Apply database migrations

```bash
python manage.py migrate
```

---

### 6. Run the development server

```bash
python manage.py runserver
```

Visit:

```
http://127.0.0.1:8000/
```

---

## 📊 Machine Learning Workflow

* Data Collection
* Data Preprocessing
* Feature Engineering
* Model Training
* Pollution Prediction
* Forecast Visualization
* Health Recommendation Generation

---

## 🎯 Future Improvements

* Real-time AQI streaming
* LSTM-based time-series forecasting
* Interactive pollution heatmaps
* Multi-city pollution prediction
* REST API support
* Docker deployment
* Cloud deployment (AWS/Azure/Render)

---

## 📄 License

This project is intended for educational and portfolio purposes.

---

## 👨‍💻 Author

**Lakshya Kumar**

AI & Machine Learning Engineer

* Python
* Machine Learning
* Deep Learning
* Django
* Generative AI
* FastAPI
* Computer Vision
