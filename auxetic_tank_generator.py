import math

import numpy as np

try:
    import cadquery as cq
    CADQUERY_AVAILABLE = True
except ImportError:
    CADQUERY_AVAILABLE = False


class AuxeticUnitCell:
    """Re-entrant auxetic unit cell geometry."""

    def __init__(self, angle=30):
        self.angle = angle
        self.nodes = []
        self.struts = []

    def generate_reentrant_geometry(self):
        """Generate nodes based on re-entrant geometry."""
        rad_angle = math.radians(self.angle)
        self.nodes.append((math.cos(rad_angle), math.sin(rad_angle)))
        self.nodes.append((math.cos(rad_angle + math.pi), math.sin(rad_angle + math.pi)))

    def create_strut(self, start, end):
        self.struts.append((start, end))


class CylindricalAuxeticTank:
    """
    Parametric cylindrical tank with auxetic (re-entrant) lattice structure.

    Default specifications:
      - Outer Diameter: 554 mm
      - Length: 950 mm
      - Thickness: 10 mm
      - Circumferential Cells: 16
      - Axial Cells: 10  (160 total cells)
    """

    def __init__(self, outer_diameter=554, length=950, thickness=10,
                 circumferential_cells=16, axial_cells=10):
        self.outer_diameter = outer_diameter
        self.length = length
        self.thickness = thickness
        self.circumferential_cells = circumferential_cells
        self.axial_cells = axial_cells
        self.inner_diameter = outer_diameter - 2 * thickness
        self.outer_radius = outer_diameter / 2.0
        self.inner_radius = self.inner_diameter / 2.0
        self._nodes = []
        self._struts = []

    # ------------------------------------------------------------------
    # Geometry generation
    # ------------------------------------------------------------------

    def generate_nodes(self):
        """
        Generate lattice nodes on inner and outer cylindrical surfaces.

        The re-entrant pattern alternates between outer-surface rings
        (even ring index) and inner-surface rings (odd ring index), with
        a half-cell angular offset on inner rings to produce the
        negative-Poisson-ratio behaviour.

        Ring layout (2*N_a + 1 rings total):
          - Even rings: outer surface, z = ring * dz
          - Odd  rings: inner surface, z = ring * dz, θ offset by half-cell
        """
        N_c = self.circumferential_cells
        N_a = self.axial_cells
        dz = self.length / (2 * N_a)   # axial spacing between successive rings

        self._nodes = []
        for ring in range(2 * N_a + 1):
            z = ring * dz
            if ring % 2 == 0:
                r = self.outer_radius
                offset = 0.0
                surface = 'outer'
            else:
                r = self.inner_radius
                offset = math.pi / N_c   # half-cell circumferential shift
                surface = 'inner'

            for i in range(N_c):
                theta = i * (2 * math.pi / N_c) + offset
                self._nodes.append({
                    'x': r * math.cos(theta),
                    'y': r * math.sin(theta),
                    'z': z,
                    'ring': ring,
                    'pos': i,
                    'surface': surface,
                })

        return self._nodes

    def generate_struts(self):
        """
        Generate struts connecting nodes.

        Three types:
        - 'outer'    : circumferential struts along outer-surface rings
        - 'inner'    : circumferential struts along inner-surface rings
        - 'diagonal' : struts connecting adjacent outer/inner rings
                       (these create the re-entrant auxetic pattern)
        """
        N_c = self.circumferential_cells
        N_a = self.axial_cells

        def node_idx(ring, pos):
            return ring * N_c + (pos % N_c)

        self._struts = []

        # Circumferential struts (one per node, closing the ring)
        for ring in range(2 * N_a + 1):
            surface = 'outer' if ring % 2 == 0 else 'inner'
            for i in range(N_c):
                self._struts.append({
                    'start': node_idx(ring, i),
                    'end':   node_idx(ring, i + 1),
                    'type':  'circumferential',
                    'surface': surface,
                })

        # Diagonal (re-entrant) struts between adjacent rings
        for ring in range(2 * N_a):
            for i in range(N_c):
                self._struts.append({
                    'start': node_idx(ring, i),
                    'end':   node_idx(ring + 1, i),
                    'type':  'diagonal',
                    'surface': 'diagonal',
                })
                self._struts.append({
                    'start': node_idx(ring, i),
                    'end':   node_idx(ring + 1, i - 1),
                    'type':  'diagonal',
                    'surface': 'diagonal',
                })

        return self._struts

    # ------------------------------------------------------------------
    # Data access helpers
    # ------------------------------------------------------------------

    def get_geometry_data(self):
        """
        Return geometry arrays suitable for visualisation.

        Returns a dict with:
          'nodes'      : dict of numpy arrays (x, y, z) and list 'surface'
          'struts'     : list of strut dicts
          'num_nodes'  : int
          'num_struts' : int
        """
        if not self._nodes:
            self.generate_nodes()
        if not self._struts:
            self.generate_struts()

        return {
            'nodes': {
                'x': np.array([n['x'] for n in self._nodes]),
                'y': np.array([n['y'] for n in self._nodes]),
                'z': np.array([n['z'] for n in self._nodes]),
                'surface': [n['surface'] for n in self._nodes],
            },
            'struts': self._struts,
            'num_nodes': len(self._nodes),
            'num_struts': len(self._struts),
        }

    def get_strut_coordinates(self):
        """
        Return strut coordinates grouped by surface type.

        Returns a dict keyed by 'outer', 'inner', 'diagonal'.
        Each value is a list of ((x1, y1, z1), (x2, y2, z2)) tuples.
        """
        if not self._nodes:
            self.generate_nodes()
        if not self._struts:
            self.generate_struts()

        segments = {'outer': [], 'inner': [], 'diagonal': []}
        for strut in self._struts:
            n1 = self._nodes[strut['start']]
            n2 = self._nodes[strut['end']]
            segments[strut['surface']].append(
                ((n1['x'], n1['y'], n1['z']),
                 (n2['x'], n2['y'], n2['z']))
            )

        return segments

    # ------------------------------------------------------------------
    # CAD / export methods (CadQuery is an optional dependency)
    # ------------------------------------------------------------------

    def create_geometry(self):
        """Create 3D solid shell geometry using CadQuery (optional)."""
        if not CADQUERY_AVAILABLE:
            print("CadQuery not available. Skipping solid geometry creation.")
            return None
        try:
            shell = (cq.Workplane("XY")
                     .cylinder(self.length, self.outer_radius)
                     .shell(-self.thickness))
            return shell
        except Exception as exc:
            print(f"Geometry creation failed: {exc}")
            return None

    def export_to_step(self, filename):
        """Export solid geometry to STEP format."""
        geometry = self.create_geometry()
        if geometry is not None:
            try:
                cq.exporters.export(geometry, filename)
                print(f"Exported STEP: {filename}")
            except Exception as exc:
                print(f"STEP export failed: {exc}")

    def export_to_stl(self, filename):
        """Export solid geometry to STL format."""
        geometry = self.create_geometry()
        if geometry is not None:
            try:
                cq.exporters.export(geometry, filename, 'STL')
                print(f"Exported STL: {filename}")
            except Exception as exc:
                print(f"STL export failed: {exc}")

    # ------------------------------------------------------------------
    # Convenience / legacy methods
    # ------------------------------------------------------------------

    def visualize(self):
        """Print a brief geometry summary and return data dict."""
        data = self.get_geometry_data()
        print(f"Tank geometry: {data['num_nodes']} nodes, {data['num_struts']} struts")
        return data

    def access_data(self):
        """Return geometry data dict."""
        return self.get_geometry_data()


if __name__ == '__main__':
    tank = CylindricalAuxeticTank()
    tank.generate_nodes()
    tank.generate_struts()
    data = tank.get_geometry_data()
    print(f"Generated tank: {data['num_nodes']} nodes, {data['num_struts']} struts")
    print(f"  Outer radius : {tank.outer_radius} mm")
    print(f"  Inner radius : {tank.inner_radius} mm")
    print(f"  Total cells  : {tank.circumferential_cells * tank.axial_cells}")