import yaml
from typing import Any, Optional
from collections import Counter

INTERACTIVE_ROLES = {
    "button",
    "link",
    "textbox",
    "checkbox",
    "radio",
    "select",
    "combobox",
    "menuitem",
}

class AriaTreeProcessor:
    def __init__(self) -> None:
        self.ref_counter = 1
        self.mappings: dict[str, dict[str, Any]] = {}
        self.role_name_counters: dict[str, Counter[tuple[str, str]]] = {}

    def process(self, yaml_str: str, frames: Optional[dict[str, str]] = None) -> dict[str, Any]:
        """
        Parses aria_snapshot YAML and returns a JSON tree with @eN references.
        """
        raw_data = yaml.safe_load(yaml_str, Loader=yaml.SafeLoader)
        if raw_data is None:
            return {"tree": [], "mappings": {}}

        if not isinstance(raw_data, (list, dict)):
            raise ValueError(f"Unexpected YAML structure: {type(raw_data).__name__}")

        # Reset counters
        self.ref_counter = 1
        self.mappings = {}
        self.role_name_counters = {"main": Counter()}
        self.iframe_counters: Counter[str] = Counter()
        
        if not isinstance(raw_data, list):
            raw_data = [raw_data]
            
        tree = self._walk(raw_data, "main", frames or {})
        
        return {
            "tree": tree,
            "mappings": self.mappings
        }

    def _walk(self, nodes: list[Any], frame_id: str, frames: dict[str, str]) -> list[dict[str, Any]]:
        result = []
        for node in nodes:
            parsed_node = self._parse_node(node)
            if not parsed_node:
                continue

            role = parsed_node["role"]
            name = parsed_node["name"]

            # Assign ref if interactive
            if role in INTERACTIVE_ROLES:
                ref = f"@e{self.ref_counter}"
                self.ref_counter += 1
                
                # Get index for .nth()
                current_frame_counters = self.role_name_counters.setdefault(frame_id, Counter())
                index = current_frame_counters[(role, name)]
                current_frame_counters[(role, name)] += 1
                
                parsed_node["ref"] = ref
                self.mappings[ref] = {
                    "role": role,
                    "name": name,
                    "index": index,
                    "frame_id": frame_id
                }

            # Depth-first: process children (nested in YAML)
            if "raw_children" in parsed_node:
                parsed_node["children"] = self._walk(parsed_node.pop("raw_children"), frame_id, frames)
            
            # Stitch iframes (also acts like children)
            if role == "iframe":
                # Strategy: 
                # 1. Try by name if name is provided in snapshot
                # 2. Try by index in current frame: "iframe_N" where N is encounter index
                
                target_frame_id = None
                if name and name in frames:
                    target_frame_id = name
                else:
                    # Positional lookup: iframe_0, iframe_1, etc.
                    idx = self.iframe_counters[frame_id]
                    self.iframe_counters[frame_id] += 1
                    
                    pos_name = f"iframe_{idx}"
                    if pos_name in frames:
                        target_frame_id = pos_name
                
                if target_frame_id:
                    frame_yaml = frames[target_frame_id]
                    frame_data = yaml.safe_load(frame_yaml, Loader=yaml.SafeLoader)
                    if frame_data:
                        if not isinstance(frame_data, (list, dict)):
                            raise ValueError(f"Unexpected frame YAML structure: {type(frame_data).__name__}")
                        if not isinstance(frame_data, list):
                            frame_data = [frame_data]
                        
                        if target_frame_id not in self.role_name_counters:
                            self.role_name_counters[target_frame_id] = Counter()
                        
                        parsed_node["children"] = self._walk(frame_data, target_frame_id, frames)

            result.append(parsed_node)
        return result

    def _parse_node(self, node: Any) -> Optional[dict[str, Any]]:
        if isinstance(node, str):
            role, name = self._split_key(node)
            return {"role": role, "name": name}
        
        if isinstance(node, dict):
            for key, value in node.items():
                role, name = self._split_key(key)
                res: dict[str, Any] = {"role": role, "name": name}
                if isinstance(value, list):
                    res["raw_children"] = value
                elif value is not None:
                    res["raw_children"] = [value]
                return res
        
        return None

    def _split_key(self, key: str) -> tuple[str, str]:
        """Splits 'role \"name\"' into (role, name)."""
        key = key.strip()
        if ' "' in key:
            parts = key.split(' "', 1)
            role = parts[0].strip()
            name = parts[1].rstrip('"')
            return role, name
        return key, ""
