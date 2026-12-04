# Versant Painter AI

Versant Painter AI turns a customer's color preferences, room or business purpose,
paint surface, natural light, and preferred finish into three coordinated paint
palette prototypes. Each concept includes a visual swatch, color names and hex
values, finish notes, and a 60/30/10 visual-coverage suggestion.

The recommendation agent runs locally using the included paint-color dataset.
It does not require an API key or send customer selections to an AI service.
The proportions are design guidance only, not a physical pigment-mixing formula.

## Run locally

Requires Python 3.10 or later.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), create an app from
   the repository's main branch.
3. Set the main file path to `streamlit_app.py` and deploy.

The root `requirements.txt` contains the app dependency. No secrets need to be
configured. Keep the paint dataset in the repository so the app can load it.

## Tests

```powershell
python -m unittest discover -s tests
```
