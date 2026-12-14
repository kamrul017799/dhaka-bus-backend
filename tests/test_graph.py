"""Unit tests for the route algorithm (app/search/graph.py) - no database, no Flask."""
from app.search.graph import Network, find_direct, find_fewest_transfers, find_routes, find_shortest_distance


def make_network():
    #  X: 1-2-3   Y: 3-4-5   Z: 5-6   Long: 1-6 (10 km)   OneWay: 7-8 only
    return Network.from_buses([
        {"id": 1, "name": "X", "route_label": "", "stops": [(1, 1.0), (2, 1.0), (3, None)]},
        {"id": 2, "name": "Y", "route_label": "", "stops": [(3, 1.0), (4, 1.0), (5, None)]},
        {"id": 3, "name": "Z", "route_label": "", "stops": [(5, 1.0), (6, None)]},
        {"id": 4, "name": "Long", "route_label": "", "stops": [(1, 10.0), (6, None)]},
        {"id": 5, "name": "OneWay", "route_label": "", "is_bidirectional": False, "stops": [(7, 1.0), (8, None)]},
    ])


def names(journey):
    return [ride.line.bus_name for ride in journey.rides]


def test_direct_bus_is_found():
    journeys = find_direct(make_network(), 1, 3)
    assert [names(j) for j in journeys] == [["X"]]
    assert journeys[0].distance_km == 2.0


def test_two_way_bus_works_backwards():
    assert [names(j) for j in find_direct(make_network(), 3, 1)] == [["X"]]


def test_one_way_bus_only_goes_forwards():
    net = make_network()
    assert len(find_routes(net, 7, 8)) == 1
    assert find_routes(net, 8, 7) == []


def test_bfs_uses_the_fewest_buses():
    assert all(j.transfers == 1 for j in find_fewest_transfers(make_network(), 2, 6))


def test_dijkstra_uses_the_fewest_km():
    journey = find_shortest_distance(make_network(), 2, 6)
    assert names(journey) == ["X", "Y", "Z"]
    assert journey.distance_km == 4.0


def test_results_are_ranked_by_changes_then_km():
    routes = find_routes(make_network(), 1, 6)
    assert names(routes[0]) == ["Long"]
    assert names(routes[1]) == ["X", "Y", "Z"]


def test_same_stop_and_unreachable_stop_give_no_routes():
    net = make_network()
    assert find_routes(net, 1, 1) == []
    assert find_routes(net, 1, 7) == []


def test_never_more_than_two_changes():
    assert all(j.transfers <= 2 for j in find_routes(make_network(), 2, 6))