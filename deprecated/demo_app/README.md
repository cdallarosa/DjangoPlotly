# Demo_App App

Django app created with Agent Framework

## Structure

```
demo_app/
├── models.py           # Data models
├── admin.py            # Admin configuration
├── urls.py             # URL patterns
├── views/              # View functions
│   ├── index.py        # Home page
│   ├── samples_page.py   # Samples page
│   ├── experiments_page.py   # Experiments page
│   └── API endpoints...
├── templates/          # HTML templates
│   └── demo_app/
│       ├── base/
│       │   ├── wrapper.html
│       │   └── home.html
│       ├── samples/
│       │   └── content.html
│       ├── experiments/
│       │   └── content.html
├── static/             # Static files
│   └── demo_app/
│       ├── css/
│       ├── js/
│       └── images/
└── utils/              # Utility functions
```

## Modules


### Samples

- **Page**: `/demo_app/samples/`
- **API**: `/demo_app/api/samples/`
- **Endpoints**:
  - GET    /demo_app/api/samples/          (list)
  - POST   /demo_app/api/samples/          (create)
  - GET    /demo_app/api/samples/<id>/     (retrieve)
  - PUT    /demo_app/api/samples/<id>/     (update)
  - DELETE /demo_app/api/samples/<id>/     (delete)
  - GET    /demo_app/api/samples_data/     (data for client-side)

### Experiments

- **Page**: `/demo_app/experiments/`
- **API**: `/demo_app/api/experiments/`
- **Endpoints**:
  - GET    /demo_app/api/experiments/          (list)
  - POST   /demo_app/api/experiments/          (create)
  - GET    /demo_app/api/experiments/<id>/     (retrieve)
  - PUT    /demo_app/api/experiments/<id>/     (update)
  - DELETE /demo_app/api/experiments/<id>/     (delete)
  - GET    /demo_app/api/experiments_data/     (data for client-side)


## Setup

1. Add to INSTALLED_APPS in settings.py:

```python
INSTALLED_APPS = [
    # ...
    'deprecated.demo_app',
]
```

2. Add to main urls.py:

```python
from django.urls import path, include

urlpatterns = [
    # ...
    path('demo_app/', include('deprecated.demo_app.urls')),
]
```

3. Run migrations:
```bash
python manage.py makemigrations demo_app
python manage.py migrate
```

4. Create superuser (if needed):
```bash
python manage.py createsuperuser
```

5. Start server:
```bash
python manage.py runserver
```

6. Visit:
- Home: http://localhost:8000/demo_app/
- Admin: http://localhost:8000/admin/

## Customization

### Models

Edit `demo_app/models.py` to add your fields:

```python
class YourModel(BaseModel):
    # Add your fields here
    custom_field = models.CharField(max_length=100)
```

### Views

Customize views in `demo_app/views/` to add business logic.

### Templates

Edit templates in `demo_app/templates/demo_app/` to customize UI.

### Static Files

Add CSS, JS, and images to `demo_app/static/demo_app/`.

## Architecture

This app follows the HTMX + Plotly.js + Tabulator.js pattern:

- **HTMX**: For dynamic interactions
- **Plotly.js**: For data visualization
- **Tabulator.js**: For interactive tables
- **Bootstrap 5**: For UI components

## API Endpoints

All API endpoints return JSON and follow REST conventions.

### Example Usage

```javascript
// Fetch data
fetch('/demo_app/api/samples_data/')
    .then(response => response.json())
    .then(data => console.log(data));

// Create record
fetch('/demo_app/api/samples/', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name: 'Test', description: 'Test data'})
})
.then(response => response.json())
.then(data => console.log(data));
```

## Development

Created with [Django Agent Framework](../../core/README.md)

To add more modules/endpoints, use the agents:

```python
from core.agents import APIAgent

agent = APIAgent()
agent.create_crud_endpoints(
    app_name='demo_app',
    resource_name='new_module',
    base_url='api/new_module'
)
```

## License

Same as parent project
