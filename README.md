# TCR Streamlit Report Viewer

A Streamlit web application for viewing and analyzing video content reports with cluster analysis. Features automatic translation from Turkish to English for improved accessibility.

## Features

- 📊 Interactive dashboard displaying video analytics and impressions
- 🔍 Cluster-based content organization
- 🌐 Automatic translation from Turkish to English using Google Translate
- 📱 Responsive design with metrics and visualizations
- 🎥 Direct links to video content

## Prerequisites

- Python 3.8 or higher
- Docker (for containerized deployment)

## Local Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd tcr-streamlit-app
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the application:
```bash
streamlit run app.py
```

4. Open your browser and navigate to `http://localhost:8501`

## Docker Deployment

### Quick Start with Docker

1. Build the Docker image:
```bash
docker build -t tcr-streamlit-app .
```

2. Run the container:
```bash
docker run -p 8501:8501 tcr-streamlit-app
```

3. Access the app at `http://localhost:8501`

### Using Docker Compose

For easier deployment:

```bash
docker-compose up
```

The app will be available at `http://localhost:8501`

## Data Format

The application expects a `pre_summaries.csv` file in the root directory, the file is created using the tcr clustering service

## Cloud Deployment Options

### Option 1: Streamlit Cloud (Free & Easy)

1. Push your code to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Sign in with GitHub
4. Deploy your app directly from your repository
5. Get a shareable URL like `https://your-app.streamlit.app`

### Option 2: Docker on Cloud Platforms

#### Deploy to AWS (ECS/Fargate)
- Use AWS ECR to store your Docker image
- Deploy using ECS with Fargate for serverless containers

#### Deploy to Google Cloud Run
```bash
gcloud run deploy tcr-streamlit-app --source . --port 8501 --allow-unauthenticated
```

#### Deploy to Azure Container Instances
```bash
az container create --resource-group myResourceGroup \
  --name tcr-streamlit-app --image tcr-streamlit-app \
  --ports 8501 --dns-name-label tcr-app
```

#### Deploy to DigitalOcean App Platform
- Connect your GitHub repository
- DigitalOcean will auto-detect the Dockerfile
- Deploy with one click

### Option 3: Heroku
```bash
heroku create your-app-name
heroku container:push web
heroku container:release web
```

## Project Structure

```
tcr-streamlit-app/
├── app.py              # Main Streamlit application
├── pre_summaries.csv         # Data file with video analytics
├── requirements.txt    # Python dependencies
├── Dockerfile         # Docker container configuration
├── docker-compose.yml # Docker Compose configuration
├── .dockerignore     # Files to exclude from Docker image
└── README.md         # This file
```

## Features Overview

### Home Page
- Summary metrics (total videos and impressions)
- List of content clusters with Turkish and English translations
- Quick navigation to detailed cluster views

### Cluster Detail Page
- Detailed cluster information
- Translated headlines and keywords
- Cluster summary
- List of all videos in the cluster with direct links

## Troubleshooting

### Translation Issues
If translations aren't working:
- Check your internet connection (Google Translate API requires connectivity)
- The app will gracefully fallback to showing original text if translation fails

### Port Already in Use
If port 8501 is already in use, change it in the docker-compose.yml or run:
```bash
docker run -p 8080:8501 tcr-streamlit-app
```

## Contributing

Feel free to submit issues and enhancement requests!

## License

[Add your license here]
