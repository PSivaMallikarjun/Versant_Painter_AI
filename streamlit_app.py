from __future__ import annotations

import html
import json

import streamlit as st

from painter_agent import PaletteConcept, load_colors, recommend_palettes


st.set_page_config(
    page_title="Versant Painter AI",
    page_icon="🎨",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .stApp { background: #f7f5f0; }
    .block-container { max-width: 1180px; padding-top: 2rem; }
    .hero {
        padding: 2rem 2.2rem; border-radius: 22px; color: #fff;
        background: linear-gradient(120deg, #173b36, #3c7263 58%, #b7774b);
        margin-bottom: 1.5rem;
    }
    .hero h1 { margin: 0 0 .45rem; font-size: 2.5rem; }
    .hero p { margin: 0; color: #e5eee8; font-size: 1.05rem; }
    .concept {
        background: #fff; border: 1px solid #e8e4dc; border-radius: 18px;
        padding: 1.15rem; min-height: 100%; box-shadow: 0 4px 16px #2621170a;
    }
    .swatch { height: 145px; border-radius: 13px; margin: .8rem 0 1rem; }
    .chip { display: inline-block; padding: 5px 9px; border-radius: 999px;
        background: #f1eee8; margin: 2px 3px 2px 0; font-size: .82rem; }
    .mixbar { height: 18px; border-radius: 999px; overflow: hidden; display: flex; margin: 12px 0; }
    .mixbar span:nth-child(1) { width: 60%; }
    .mixbar span:nth-child(2) { width: 30%; }
    .mixbar span:nth-child(3) { width: 10%; }
    .note { color: #5b625b; font-size: .9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <h1>Versant Painter AI</h1>
      <p>Find a color story that feels like you — for your home, studio, shop, or workplace.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

try:
    colors = load_colors()
except (OSError, ValueError) as error:
    st.error(f"Could not load the paint color library: {error}")
    st.stop()

with st.form("painter_preferences"):
    st.subheader("Tell us about your space")
    left, right = st.columns(2)
    with left:
        space = st.selectbox(
            "What are you painting?",
            [
                "Living room",
                "Bedroom",
                "Kitchen",
                "Home office",
                "Retail outlet / showroom",
                "Cafe / restaurant",
                "Salon / creative studio",
                "Exterior facade",
            ],
        )
        surface = st.selectbox(
            "Paint surface",
            ["interior wall", "exterior wall", "wood", "metal"],
            format_func=lambda value: {
                "interior wall": "Interior walls",
                "exterior wall": "Exterior walls",
                "wood": "Woodwork / cabinets",
                "metal": "Metal fixtures",
            }[value],
        )
        style = st.selectbox(
            "Look and feel",
            [
                "Calm & restorative",
                "Warm & welcoming",
                "Modern & minimal",
                "Bold & expressive",
                "Premium & dramatic",
                "Coastal & airy",
            ],
        )
    with right:
        preferred_colors = st.multiselect(
            "Colors you are drawn to (choose up to 3)",
            [color.name for color in colors],
            max_selections=3,
            placeholder="Pick colors you already love",
        )
        st.caption("Recommendations prioritize colors listed for your selected paint surface.")
        light = st.select_slider(
            "Natural light in the space",
            options=["Low", "Moderate", "Bright"],
            value="Moderate",
        )
        finish = st.selectbox("Preferred finish", ["Matte", "Satin", "Gloss"])

    submitted = st.form_submit_button("Create my color prototypes", type="primary", use_container_width=True)

if submitted:
    try:
        st.session_state["concepts"] = recommend_palettes(
            colors,
            preferred_colors=preferred_colors,
            style=style,
            space=space,
            surface=surface,
            finish=finish.lower(),
            natural_light=light,
        )
        st.session_state["request"] = {
            "space": space,
            "surface": surface,
            "style": style,
            "light": light,
            "preferred_colors": preferred_colors,
            "finish": finish,
        }
    except ValueError as error:
        st.error(f"Could not create recommendations: {error}")


def render_concept(concept: PaletteConcept) -> None:
    st.markdown(
        f"""
        <div class="concept">
          <div class="chip">{html.escape(concept.title)}</div>
          <div class="swatch" style="background:linear-gradient(115deg,
            {concept.main.hex} 0%, {concept.main.hex} 60%,
            {concept.accent.hex} 60%, {concept.accent.hex} 90%,
            {concept.trim.hex} 90%, {concept.trim.hex} 100%);"></div>
          <h3>{html.escape(concept.main.name)} + {html.escape(concept.accent.name)}</h3>
          <p class="note">{html.escape(concept.reason)}</p>
          <div class="mixbar">
            <span style="background:{concept.main.hex}"></span>
            <span style="background:{concept.accent.hex}"></span>
            <span style="background:{concept.trim.hex}"></span>
          </div>
          <span class="chip">60% {html.escape(concept.main.name)}</span>
          <span class="chip">30% {html.escape(concept.accent.name)}</span>
          <span class="chip">10% {html.escape(concept.trim.name)}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.expander(f"Color details · {concept.title}"):
        for role, color, proportion in (
            ("Main", concept.main, "60%"),
            ("Accent", concept.accent, "30%"),
            ("Trim", concept.trim, "10%"),
        ):
            st.markdown(
                f"<span style='display:inline-block;width:14px;height:14px;border-radius:4px;"
                f"background:{color.hex};vertical-align:middle'></span> "
                f"**{role} · {html.escape(color.name)}** `{color.hex}` — "
                f"{proportion}; dataset finish: {html.escape(color.sheen)}; "
                f"listed for: {html.escape(color.suitability)}",
                unsafe_allow_html=True,
            )
            st.caption(color.description)
        st.caption(f"Selected finish: {concept.finish.title()}")


concepts = st.session_state.get("concepts", [])
request = st.session_state.get("request")
if concepts and request:
    st.divider()
    st.subheader("Your tailored prototypes")
    st.caption(
        f"{request['space']} · {request['surface'].replace('_', ' ').title()} · "
        f"{request['style']} · {request['light']} natural light"
    )
    columns = st.columns(3)
    for column, concept in zip(columns, concepts):
        with column:
            render_concept(concept)

    export = {
        "customer_preferences": request,
        "mix_note": "60/30/10 are visual coverage proportions, not a physical pigment-mixing formula.",
        "prototypes": [
            {
                "title": concept.title,
                "finish": concept.finish,
                "reason": concept.reason,
                "colors": [
                    {"role": role, "name": color.name, "hex": color.hex, "visual_share": share}
                    for role, color, share in (
                        ("main", concept.main, "60%"),
                        ("accent", concept.accent, "30%"),
                        ("trim", concept.trim, "10%"),
                    )
                ],
            }
            for concept in concepts
        ],
    }
    st.download_button(
        "Download your palette brief",
        data=json.dumps(export, indent=2),
        file_name="versant-palette-brief.json",
        mime="application/json",
    )

st.divider()
st.caption(
    "Recommendations are generated locally from the included paint-color library and your selections. "
    "Color on screen can differ from real paint; test physical samples in your actual lighting. "
    "The 60/30/10 proportions describe visual coverage, not a safe or exact pigment recipe."
)
