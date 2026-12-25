"""Local 3D load diagram, in metres relative to the minimum bay corner."""

from itertools import product
from typing import TYPE_CHECKING

import plotly.graph_objects as go

if TYPE_CHECKING:
    from examples.payload_planning.planner import Plan


def diagram(plan: "Plan", bay: list[float]) -> go.Figure:
    fig = go.Figure()
    corners = list(product((0, 1), repeat=3))
    lines = []
    for i, a in enumerate(corners):
        for b in corners[i + 1 :]:
            if sum(x != y for x, y in zip(a, b)) == 1:
                lines.extend([tuple(x * d for x, d in zip(pt, bay)) for pt in (a, b)])
                lines.append((None, None, None))
    x, y, z = zip(*lines)
    fig.add_trace(
        go.Scatter3d(
            x=x,
            y=y,
            z=z,
            mode="lines",
            line=dict(color="#8393a8", width=3),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    colors = ["#108c91", "#ed9d3e", "#5773cb", "#b45788"]
    faces = [
        (0, 1, 3, 2),
        (4, 6, 7, 5),
        (0, 4, 5, 1),
        (2, 3, 7, 6),
        (0, 2, 6, 4),
        (1, 5, 7, 3),
    ]
    i, j, k = zip(*(t for a, b, c, d in faces for t in ((a, b, c), (a, c, d))))
    for idx, box in enumerate(plan.placements):
        x, y, z = zip(
            *(
                tuple(o + d * u for o, d, u in zip(box.origin_m, box.size_m, p))
                for p in corners
            )
        )
        fig.add_trace(
            go.Mesh3d(
                x=x,
                y=y,
                z=z,
                i=i,
                j=j,
                k=k,
                flatshading=True,
                name=f"{box.name} · {box.mass_kg:g} кг",
                color=colors[idx % len(colors)],
                opacity=0.62,
                showlegend=True,
                hoverinfo="name",
            )
        )
    x0, y0, z0 = plan.center_m
    fig.add_trace(
        go.Scatter3d(
            x=[x0],
            y=[y0],
            z=[z0],
            name="Центр масс груза",
            mode="markers",
            marker=dict(size=6, color="#cf3647"),
        )
    )
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=0, r=0, t=0, b=30),
        height=460,
        legend=dict(orientation="h", y=-0.04),
        scene=dict(
            aspectmode="data",
            xaxis_title="X, м",
            yaxis_title="Y, м",
            zaxis_title="Z, м",
            camera=dict(eye=dict(x=1.35, y=-1.85, z=1.05)),
        ),
    )
    return fig
