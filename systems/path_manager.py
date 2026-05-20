from constants import HUD_BOTTOM_HEIGHT


class PathManager:

    def load_from_tilemap(self, tile_map) -> list[tuple[float, float]]:
        obj_list = tile_map.object_lists.get("waypoints", [])
        if not obj_list:
            return []

        waypoints: list[tuple[int, float, float]] = []

        for obj in obj_list:
            order = int(obj.properties.get("order", 0))
            if isinstance(obj.shape, (list, tuple)) and len(obj.shape) >= 2:
                tx, ty = obj.shape[0], obj.shape[1]
            else:
                continue
            waypoints.append((order, float(tx), float(ty) + HUD_BOTTOM_HEIGHT))

        waypoints.sort(key=lambda w: w[0])
        return [(x, y) for _, x, y in waypoints]
