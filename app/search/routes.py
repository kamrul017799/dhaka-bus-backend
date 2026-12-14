"""
app/search/routes.py - the search endpoint, the main feature of the app.

    GET /api/search?from_stop=<id>&to_stop=<id>    public

HOW IT CONNECTS
    routes -> schemas.py (check the query) -> service.search_routes()
    -> graph.py (algorithm) + fare.py (fares) -> SearchOut JSON for React.
"""
from apiflask import APIBlueprint

from app.search import service
from app.search.schemas import SearchOut, SearchQuery

bp = APIBlueprint("search", __name__, url_prefix="/api/search", tag="Search")


@bp.get("")
@bp.input(SearchQuery, location="query", arg_name="query")
@bp.output(SearchOut)
@bp.doc(summary="Find buses between two stops (direct first, then 1-2 changes)", responses=[400, 404])
def search(query):
    return service.search_routes(query["from_stop"], query["to_stop"])