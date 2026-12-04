from __future__ import annotations

import colorsys
import csv
import re
from dataclasses import dataclass
from pathlib import Path


DATASET_PATH = Path(__file__).with_name("Extended Paint Color Dataset.csv")


@dataclass(frozen=True)
class PaintColor:
    name: str
    description: str
    rgb: tuple[int, int, int]
    hex: str
    sheen: str
    suitability: str

    @property
    def hsl(self) -> tuple[float, float, float]:
        red, green, blue = (channel / 255 for channel in self.rgb)
        hue, lightness, saturation = colorsys.rgb_to_hls(red, green, blue)
        return hue * 360, saturation, lightness


@dataclass(frozen=True)
class PaletteConcept:
    title: str
    main: PaintColor
    accent: PaintColor
    trim: PaintColor
    finish: str
    reason: str


def load_colors(path: Path = DATASET_PATH) -> list[PaintColor]:
    colors: list[PaintColor] = []
    with path.open(encoding="utf-8-sig", newline="") as dataset:
        for row in csv.reader(dataset):
            if not row or row[0].strip().lower() == "color_id":
                continue
            if len(row) == 7:
                _, name, description, rgb_text, hex_value, sheen, suitability = row
            elif len(row) == 9:
                _, name, description = row[:3]
                rgb_text = ",".join(row[3:6])
                hex_value, sheen, suitability = row[6:]
            else:
                raise ValueError(f"Unexpected paint dataset row with {len(row)} columns.")

            channels = tuple(int(value) for value in re.findall(r"\d+", rgb_text))
            hex_value = hex_value.strip()
            if len(channels) != 3 or any(channel > 255 for channel in channels):
                raise ValueError(f"Invalid RGB value for {name}.")
            if not re.fullmatch(r"#[0-9A-Fa-f]{6}", hex_value):
                raise ValueError(f"Invalid hex color for {name}.")
            colors.append(
                PaintColor(
                    name=name.strip(),
                    description=description.strip(),
                    rgb=(channels[0], channels[1], channels[2]),
                    hex=hex_value.upper(),
                    sheen=sheen.strip().lower(),
                    suitability=suitability.strip().lower(),
                )
            )
    if not colors:
        raise ValueError(f"No paint colors were found in {path}.")
    return colors


STYLE_PROFILES = {
    "Calm & restorative": {
        "hues": (150, 210),
        "saturation": 0.34,
        "lightness": 0.66,
        "guidance": "A softer, lower-contrast direction that keeps the room feeling restful.",
    },
    "Warm & welcoming": {
        "hues": (15, 75),
        "saturation": 0.48,
        "lightness": 0.66,
        "guidance": "Warm undertones make shared spaces feel inviting and comfortable.",
    },
    "Modern & minimal": {
        "hues": (190, 260),
        "saturation": 0.16,
        "lightness": 0.67,
        "guidance": "A restrained palette uses clean neutrals and one considered color accent.",
    },
    "Bold & expressive": {
        "hues": (0, 360),
        "saturation": 0.68,
        "lightness": 0.53,
        "guidance": "A confident focal color is balanced with a quieter supporting shade.",
    },
    "Premium & dramatic": {
        "hues": (215, 310),
        "saturation": 0.44,
        "lightness": 0.39,
        "guidance": "Deeper tones and a controlled accent create a polished, dramatic effect.",
    },
    "Coastal & airy": {
        "hues": (175, 220),
        "saturation": 0.35,
        "lightness": 0.76,
        "guidance": "Light blue-green tones and soft trim keep the scheme open and breezy.",
    },
}

SPACE_GUIDANCE = {
    "Living room": "Balanced colors work well across changing daylight and everyday use.",
    "Bedroom": "Gentler contrast can support a quieter, more restful atmosphere.",
    "Kitchen": "A clear accent can add energy while a lighter main color keeps the room fresh.",
    "Home office": "A composed main color helps limit visual distraction during focused work.",
    "Retail outlet / showroom": "A recognizable accent can frame displays without competing with products.",
    "Cafe / restaurant": "Warm, welcoming accents can make the space feel sociable.",
    "Salon / creative studio": "A distinctive palette can reinforce the studio's character and backdrop.",
    "Exterior facade": "Check the chosen color outdoors at different times of day before committing.",
}


def _hue_distance(first: float, second: float) -> float:
    return abs((first - second + 180) % 360 - 180)


def _style_score(color: PaintColor, profile: dict[str, float | tuple[int, int]]) -> float:
    hue, saturation, lightness = color.hsl
    hue_range = profile["hues"]
    assert isinstance(hue_range, tuple)
    if hue_range == (0, 360):
        hue_score = 1.0
    else:
        midpoint = (hue_range[0] + hue_range[1]) / 2
        half_range = (hue_range[1] - hue_range[0]) / 2
        hue_score = max(0.0, 1 - _hue_distance(hue, midpoint) / half_range)
    saturation_score = 1 - min(1.0, abs(saturation - float(profile["saturation"])) / 0.7)
    lightness_score = 1 - min(1.0, abs(lightness - float(profile["lightness"])) / 0.75)
    return 0.50 * hue_score + 0.25 * saturation_score + 0.25 * lightness_score


def recommend_palettes(
    colors: list[PaintColor],
    *,
    preferred_colors: list[str],
    style: str,
    space: str,
    surface: str,
    finish: str,
    natural_light: str = "Moderate",
) -> list[PaletteConcept]:
    if style not in STYLE_PROFILES:
        raise ValueError(f"Unsupported style: {style}")
    if space not in SPACE_GUIDANCE:
        raise ValueError(f"Unsupported space: {space}")
    if natural_light not in {"Low", "Moderate", "Bright"}:
        raise ValueError(f"Unsupported natural light level: {natural_light}")
    if not colors:
        raise ValueError("At least one paint color is required.")

    profile = dict(STYLE_PROFILES[style])
    profile["lightness"] = max(
        0.15,
        min(
            0.88,
            float(profile["lightness"])
            + {"Low": 0.10, "Moderate": 0.0, "Bright": -0.07}[natural_light],
        ),
    )
    selected_order = {name.casefold(): index for index, name in enumerate(preferred_colors)}
    selected = set(selected_order)
    suitable = [color for color in colors if surface.casefold() in color.suitability]
    if len(suitable) < 3:
        suitable = colors

    def main_order(color: PaintColor) -> tuple[int, int, float]:
        selected_index = selected_order.get(color.name.casefold())
        if selected_index is not None:
            return 0, selected_index, 0.0
        return 1, 0, -_style_score(color, profile)

    main_choices = sorted(suitable, key=main_order)[:3]
    concepts: list[PaletteConcept] = []
    titles = ("Signature direction", "Softer alternative", "Statement alternative")
    for index, main in enumerate(main_choices):
        main_hue = main.hsl[0]

        def accent_score(color: PaintColor) -> float:
            hue, saturation, lightness = color.hsl
            complement = _hue_distance(hue, (main_hue + 180) % 360) / 180
            contrast = abs(lightness - main.hsl[2])
            varied = min(1.0, saturation + 0.25)
            favorite_bonus = 0.28 if color.name.casefold() in selected else 0
            return 0.50 * (1 - complement) + 0.25 * contrast + 0.12 * varied + favorite_bonus

        accent_choices = sorted(
            (color for color in suitable if color.name != main.name),
            key=accent_score,
            reverse=True,
        )
        accent = accent_choices[index % len(accent_choices)] if accent_choices else main
        trim_candidates = [
            color for color in suitable if color.name not in {main.name, accent.name}
        ]
        if not trim_candidates:
            trim_candidates = [
                color for color in colors if color.name not in {main.name, accent.name}
            ]
        trim = min(
            trim_candidates,
            key=lambda color: color.hsl[1] + abs(color.hsl[2] - 0.88),
        )

        preference_note = (
            f" It includes your selected color {main.name}."
            if main.name.casefold() in selected
            else ""
        )
        light_note = {
            "Low": " The main color is biased lighter to help a low-light room feel more open.",
            "Moderate": "",
            "Bright": " The main color is biased a little deeper to retain definition in bright light.",
        }[natural_light]
        concepts.append(
            PaletteConcept(
                title=titles[index],
                main=main,
                accent=accent,
                trim=trim,
                finish=finish,
                reason=f"{profile['guidance']} {SPACE_GUIDANCE[space]}{light_note}{preference_note}",
            )
        )
    return concepts
