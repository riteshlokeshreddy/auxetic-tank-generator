"""
visualize_tank.py
=================
Visualization module for the cylindrical auxetic tank generator.

Provides:
  - Interactive 3D HTML visualization via Plotly
  - Static high-resolution PNG images via Matplotlib
  - Multiple viewing angles: isometric, top, side, front
  - Color-coded outer surface (blue), inner surface (red), re-entrant struts (green)

Usage::

    from visualize_tank import generate_all_views
    from auxetic_tank_generator import CylindricalAuxeticTank

    tank = CylindricalAuxeticTank()
    tank.generate_nodes()
    tank.generate_struts()
    generate_all_views(tank, output_dir='output')
"""

import os

import numpy as np
import matplotlib
matplotlib.use('Agg')  # non-interactive backend for file export
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401 (registers 3D projection)
from matplotlib.lines import Line2D

try:
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

from auxetic_tank_generator import CylindricalAuxeticTank

# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------
_COLOR_OUTER    = '#4da6ff'   # light blue  – outer surface struts / nodes
_COLOR_INNER    = '#ff6b6b'   # light red   – inner surface struts / nodes
_COLOR_DIAGONAL = '#51e560'   # green       – re-entrant (diagonal) struts
_BG_DARK        = '#0a0a0a'   # plot background


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _segments_to_xyz(segments):
    """Convert a list of ((x1,y1,z1),(x2,y2,z2)) segments to plottable arrays.

    NaN values are inserted between segments so that a single ``plot3D``
    call draws all disconnected line segments without joining them.
    """
    x, y, z = [], [], []
    for (x1, y1, z1), (x2, y2, z2) in segments:
        x += [x1, x2, np.nan]
        y += [y1, y2, np.nan]
        z += [z1, z2, np.nan]
    return x, y, z


# ---------------------------------------------------------------------------
# Plotly interactive visualization
# ---------------------------------------------------------------------------

def create_plotly_visualization(tank, output_path=None):
    """Create an interactive 3D HTML visualization using Plotly.

    Parameters
    ----------
    tank : CylindricalAuxeticTank
        Tank instance with geometry already generated.
    output_path : str or None
        Path to save the ``.html`` file.  When *None* the figure is returned
        without saving.

    Returns
    -------
    plotly.graph_objects.Figure or None
        The Plotly figure, or *None* if Plotly is not installed.
    """
    if not PLOTLY_AVAILABLE:
        print("Plotly not available – skipping interactive visualization.")
        return None

    data = tank.get_geometry_data()
    nodes = data['nodes']
    strut_coords = tank.get_strut_coordinates()

    outer_mask = np.array([s == 'outer' for s in nodes['surface']])
    inner_mask = ~outer_mask

    traces = []

    # --- nodes ---
    traces.append(go.Scatter3d(
        x=nodes['x'][outer_mask].tolist(),
        y=nodes['y'][outer_mask].tolist(),
        z=nodes['z'][outer_mask].tolist(),
        mode='markers',
        marker=dict(size=3, color=_COLOR_OUTER, opacity=0.9),
        name='Outer Surface Nodes',
    ))
    traces.append(go.Scatter3d(
        x=nodes['x'][inner_mask].tolist(),
        y=nodes['y'][inner_mask].tolist(),
        z=nodes['z'][inner_mask].tolist(),
        mode='markers',
        marker=dict(size=3, color=_COLOR_INNER, opacity=0.9),
        name='Inner Surface Nodes',
    ))

    # --- struts ---
    strut_styles = {
        'outer':    (_COLOR_OUTER,    'Outer Surface Struts'),
        'inner':    (_COLOR_INNER,    'Inner Surface Struts'),
        'diagonal': (_COLOR_DIAGONAL, 'Re-entrant Struts'),
    }
    for surface_type, (color, label) in strut_styles.items():
        xl, yl, zl = _segments_to_xyz(strut_coords[surface_type])
        traces.append(go.Scatter3d(
            x=xl, y=yl, z=zl,
            mode='lines',
            line=dict(color=color, width=2),
            name=label,
        ))

    layout = go.Layout(
        title=dict(
            text=(
                f'Cylindrical Auxetic Tank – Interactive 3D View<br>'
                f'<sup>OD {tank.outer_diameter} mm | L {tank.length} mm | '
                f'{tank.circumferential_cells}×{tank.axial_cells} cells | '
                f't {tank.thickness} mm</sup>'
            ),
            font=dict(size=16, color='white'),
        ),
        scene=dict(
            xaxis=dict(title='X (mm)', showgrid=True, gridcolor='#333'),
            yaxis=dict(title='Y (mm)', showgrid=True, gridcolor='#333'),
            zaxis=dict(title='Z (mm)', showgrid=True, gridcolor='#333'),
            bgcolor='#0d0d0d',
            aspectmode='data',
            camera=dict(eye=dict(x=1.6, y=1.6, z=0.8)),
        ),
        paper_bgcolor='#0d0d0d',
        font=dict(color='white'),
        legend=dict(
            x=0.01, y=0.99,
            bgcolor='rgba(0,0,0,0.5)',
            bordercolor='#444',
        ),
        margin=dict(l=0, r=0, t=70, b=0),
    )

    fig = go.Figure(data=traces, layout=layout)

    if output_path:
        fig.write_html(output_path)
        print(f"Interactive visualization saved: {output_path}")

    return fig


# ---------------------------------------------------------------------------
# Matplotlib static views
# ---------------------------------------------------------------------------

_VIEW_ANGLES = {
    'isometric': (30,  45),
    'top':       (90,   0),
    'side':      ( 5,  90),
    'front':     ( 5,   0),
}

_VIEW_TITLES = {
    'isometric': 'Isometric View',
    'top':       'Top View (Axial)',
    'side':      'Side Profile',
    'front':     'Front View',
}


def create_matplotlib_view(tank, view='isometric', output_path=None, dpi=150):
    """Render a static 3D view of the tank and optionally save to PNG.

    Parameters
    ----------
    tank : CylindricalAuxeticTank
        Tank instance with geometry already generated.
    view : str
        One of ``'isometric'``, ``'top'``, ``'side'``, ``'front'``.
    output_path : str or None
        Path to save the PNG file.  When *None* the figure is returned without
        saving.
    dpi : int
        Resolution for the saved image.

    Returns
    -------
    matplotlib.figure.Figure
    """
    data = tank.get_geometry_data()
    nodes = data['nodes']
    strut_coords = tank.get_strut_coordinates()

    fig = plt.figure(figsize=(12, 10), facecolor=_BG_DARK)
    ax = fig.add_subplot(111, projection='3d', facecolor=_BG_DARK)

    elev, azim = _VIEW_ANGLES.get(view, (30, 45))
    ax.view_init(elev=elev, azim=azim)

    # --- struts ---
    strut_draw_params = {
        'outer':    (_COLOR_OUTER,    0.65, 0.7),
        'inner':    (_COLOR_INNER,    0.65, 0.7),
        'diagonal': (_COLOR_DIAGONAL, 0.80, 1.0),
    }
    for surface_type, (color, alpha, lw) in strut_draw_params.items():
        xl, yl, zl = _segments_to_xyz(strut_coords[surface_type])
        ax.plot3D(xl, yl, zl, color=color, linewidth=lw, alpha=alpha)

    # --- nodes ---
    outer_mask = np.array([s == 'outer' for s in nodes['surface']])
    inner_mask = ~outer_mask

    ax.scatter(
        nodes['x'][outer_mask], nodes['y'][outer_mask], nodes['z'][outer_mask],
        c=_COLOR_OUTER, s=8, alpha=0.95, depthshade=False,
    )
    ax.scatter(
        nodes['x'][inner_mask], nodes['y'][inner_mask], nodes['z'][inner_mask],
        c=_COLOR_INNER, s=8, alpha=0.95, depthshade=False,
    )

    # --- axis limits and labels ---
    R = tank.outer_radius * 1.1
    ax.set_xlim(-R, R)
    ax.set_ylim(-R, R)
    ax.set_zlim(0, tank.length)

    ax.set_xlabel('X (mm)', color='white', labelpad=8)
    ax.set_ylabel('Y (mm)', color='white', labelpad=8)
    ax.set_zlabel('Z (mm)', color='white', labelpad=8)
    ax.tick_params(colors='white', labelsize=7)

    for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
        pane.fill = False
        pane.set_edgecolor('#2a2a2a')
    ax.grid(True, color='#2a2a2a', alpha=0.5, linewidth=0.5)

    # --- title ---
    title = (
        f'Cylindrical Auxetic Tank  –  {_VIEW_TITLES.get(view, view)}\n'
        f'OD: {tank.outer_diameter} mm  |  L: {tank.length} mm  |  '
        f'{tank.circumferential_cells}×{tank.axial_cells} cells  |  '
        f't: {tank.thickness} mm'
    )
    ax.set_title(title, color='white', fontsize=10, pad=14)

    # --- legend ---
    legend_elements = [
        Line2D([0], [0], color=_COLOR_OUTER,    linewidth=2,
               label='Outer Surface'),
        Line2D([0], [0], color=_COLOR_INNER,    linewidth=2,
               label='Inner Surface'),
        Line2D([0], [0], color=_COLOR_DIAGONAL, linewidth=2,
               label='Re-entrant Struts'),
    ]
    ax.legend(
        handles=legend_elements,
        loc='upper left',
        facecolor='#1a1a1a',
        edgecolor='#444444',
        labelcolor='white',
        fontsize=8,
    )

    plt.tight_layout()

    if output_path:
        plt.savefig(
            output_path, dpi=dpi, bbox_inches='tight',
            facecolor=_BG_DARK, edgecolor='none',
        )
        print(f"Saved: {output_path}")
        plt.close(fig)

    return fig


# ---------------------------------------------------------------------------
# Batch generation helper
# ---------------------------------------------------------------------------

def generate_all_views(tank, output_dir='output', dpi=150):
    """Generate all standard view images and the interactive HTML file.

    Parameters
    ----------
    tank : CylindricalAuxeticTank
        Tank instance with geometry already generated.
    output_dir : str
        Directory in which to save all output files (created if absent).
    dpi : int
        Resolution for PNG images.

    Returns
    -------
    dict
        Mapping of view name → saved file path.
    """
    os.makedirs(output_dir, exist_ok=True)

    output_files = {}
    for view in ('isometric', 'top', 'side', 'front'):
        path = os.path.join(output_dir, f'auxetic_tank_{view}.png')
        create_matplotlib_view(tank, view=view, output_path=path, dpi=dpi)
        output_files[view] = path

    if PLOTLY_AVAILABLE:
        html_path = os.path.join(output_dir, 'auxetic_tank_interactive.html')
        create_plotly_visualization(tank, output_path=html_path)
        output_files['interactive'] = html_path

    return output_files
