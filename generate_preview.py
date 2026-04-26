"""
generate_preview.py
===================
Automatically generates 3D preview images for the cylindrical auxetic tank.

Usage::

    python generate_preview.py

Output files are saved to the ``output/`` directory:

  - ``output/auxetic_tank_isometric.png``   – full isometric 3D view
  - ``output/auxetic_tank_top.png``         – top-down view (16 circumferential cells)
  - ``output/auxetic_tank_side.png``        – side profile (10 axial cells)
  - ``output/auxetic_tank_front.png``       – front view
  - ``output/auxetic_tank_interactive.html``– interactive Plotly visualization
"""

from auxetic_tank_generator import CylindricalAuxeticTank
from visualize_tank import generate_all_views

# ---------------------------------------------------------------------------
# Tank specifications (fixed per requirements)
# ---------------------------------------------------------------------------
OUTER_DIAMETER        = 554   # mm
LENGTH                = 950   # mm
THICKNESS             = 10    # mm
CIRCUMFERENTIAL_CELLS = 16
AXIAL_CELLS           = 10
OUTPUT_DIR            = 'output'
IMAGE_DPI             = 150


def main():
    print("=" * 60)
    print("  Auxetic Tank Preview Generator")
    print("=" * 60)
    print()
    print("Tank Specifications:")
    print(f"  Outer Diameter        : {OUTER_DIAMETER} mm")
    print(f"  Length                : {LENGTH} mm")
    print(f"  Thickness             : {THICKNESS} mm")
    print(f"  Circumferential Cells : {CIRCUMFERENTIAL_CELLS}")
    print(f"  Axial Cells           : {AXIAL_CELLS}")
    print(f"  Total Cells           : {CIRCUMFERENTIAL_CELLS * AXIAL_CELLS}")
    print()

    # Build the tank
    tank = CylindricalAuxeticTank(
        outer_diameter=OUTER_DIAMETER,
        length=LENGTH,
        thickness=THICKNESS,
        circumferential_cells=CIRCUMFERENTIAL_CELLS,
        axial_cells=AXIAL_CELLS,
    )

    print("Generating lattice geometry…")
    tank.generate_nodes()
    tank.generate_struts()
    data = tank.get_geometry_data()
    print(f"  {data['num_nodes']} nodes  |  {data['num_struts']} struts")
    print()

    print("Rendering preview images…")
    output_files = generate_all_views(tank, output_dir=OUTPUT_DIR, dpi=IMAGE_DPI)

    print()
    print("=" * 60)
    print(f"  All files saved to  '{OUTPUT_DIR}/'")
    print("=" * 60)
    for view, path in output_files.items():
        print(f"  {view:<12} →  {path}")
    print("=" * 60)


if __name__ == '__main__':
    main()
