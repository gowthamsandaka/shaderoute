import networkx as nx
from shapely.geometry import LineString

from shaderoute.routes import nearest_graph_node, sample_line


def test_route_sampling_includes_start_and_end_at_five_metre_spacing():
    line = LineString([(80.0, 13.0), (80.0001, 13.0)])
    points = sample_line(line, spacing_m=5)
    assert len(points) == 4
    assert points[0].distance(line.interpolate(0)) < 1e-8
    assert points[-1].distance(line.interpolate(line.length)) < 1e-8


def test_nearest_walking_node_uses_metric_distance():
    graph = nx.MultiDiGraph(crs="EPSG:4326")
    graph.add_node(1, x=80.0, y=13.0)
    graph.add_node(2, x=80.0001, y=13.0)
    assert nearest_graph_node(graph, 13.0, 80.00009) == 2
