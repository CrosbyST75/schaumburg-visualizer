import posixpath
from typing import Any
import rerun.blueprint as rrb
class Blueprint_Factory:
    CONTAINERS: dict[str, type] = {
            "horizontal": rrb.Horizontal,
            "vertical" : rrb.Vertical,
            "tabs" : rrb.Tabs,
            "grid" : rrb.Grid
            }

    VIEWS: dict[str, type] = {
        "spatial3d": rrb.Spatial3DView,
        "spatial2d": rrb.Spatial2DView,
        "timeseries": rrb.TimeSeriesView,
        "text_log": rrb.TextLogView,
        "text_document": rrb.TextDocumentView,
        "bar_chart": rrb.BarChartView,
        "tensor": rrb.TensorView,
    }
    
    def from_cfg(self, cfg : dict[str, Any]) -> rrb.Blueprint:
        # We need to iterate down basically and then provide our containers
        root = cfg.get("layout")
        if root is None:
            raise SyntaxError("'layout', needs to be defined with arrangement.")

        root_container = self._build_container(root[0])
        return rrb.Blueprint(root_container)

    def _build_view(self, cfg : dict[str, Any]) -> rrb.View:
        type = cfg.get("type", "NONE")
        match type:
            case "spatial3d":
                view = rrb.Spatial3DView()
            case "timeseries":
                view = rrb.TimeSeriesView()
            case _:
                avail = (", ".join(sorted(self.VIEWS.keys())))
                raise KeyError(f"Type {type}, does not exist in the blueprint factories configuration. Try one of the following instead: {avail}")
        #
        # ToDo: Add helper function to verify connection
        contents = cfg.get("contents", [])
        print(type)
        print(contents)
        view.origin = self._match_contents_to_nearest_path(contents)
        view.name = self._match_contents_to_nearest_path(contents)
        return view

    def _build_container(self, cfg : dict[str, Any]) -> rrb.Container:
        # This recursive function will have the container constructed last
        contents = cfg.get("contents", [])
        collection = []
        for item in contents:
            item_type = item.get("type", "NONE")
            if item_type in self.CONTAINERS:
                collection.append(self._build_container(item))
            elif item_type in self.VIEWS:
                collection.append(self._build_view(item))
            else:
                # Improve error handling here
                raise KeyError(f"Type {item_type} is not a valid type for containers or views.")
        type = cfg.get("type")
        match type:
            case "horizontal":
                return rrb.Horizontal(*collection)
            case "vertical":
                return rrb.Vertical(*collection)
            case "grid":
                return rrb.Grid(*collection)
            case "tabs":
                return rrb.Tabs(*collection)
            case _:
                avail = (", ".join(sorted(self.CONTAINERS.keys())))
                raise KeyError(f"Type {type}, does not exist in the blueprint factories configuration. Try one of the following instead: {avail}")

    def _match_contents_to_nearest_path(self, contents : list[str]) -> str:

        if not contents:
                return "/"

        if len(contents) == 1:
            return contents[0]
        # Ensure all paths start with '/' for consistent root behavior
        normalized = [p if p.startswith("/") else "/" + p for p in contents]
        common = posixpath.commonpath(normalized)
        return common if common else "/"
