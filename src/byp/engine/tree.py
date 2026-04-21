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
        raw_data = yaml.safe_load(yaml_str)
        if raw_data is None:
            return {"tree": [], "mappings": {}}

        # If it's a single dict (like when it's just one root node), wrap it in a list
        if isinstance(raw_data, dict) and not isinstance(raw_data, list):
            # This is tricky because a list in YAML starts with '-'
            # - button "Login" is parsed as a list of one string by yaml.safe_load?
            # NO, - button "Login" is a list: ["button \"Login\""]
            pass
        
        # Reset counters
        self.ref_counter = 1
        self.mappings = {}
        self.role_name_counters = {"main": Counter()}
        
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

            # Assign children first if they exist (depth-first traversal order requires visiting kids if they are in the node)
            if "raw_children" in parsed_node:
                parsed_node["children"] = self._walk(parsed_node.pop("raw_children"), frame_id, frames)
            
            role = parsed_node["role"]
            name = parsed_node["name"]
            
            # Stitch iframes (done BEFORE children because frame IS children)
            if role == "iframe":
                frame_name = name
                if frame_name in frames:
                    frame_yaml = frames[frame_name]
                    frame_data = yaml.safe_load(frame_yaml)
                    if not isinstance(frame_data, list):
                        frame_data = [frame_data]
                    
                    if frame_name not in self.role_name_counters:
                        self.role_name_counters[frame_name] = Counter()
                    
                    parsed_node["children"] = self._walk(frame_data, frame_name, frames)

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

            result.append(parsed_node)
        return result

    def _parse_node(self, node: Any) -> Optional[dict[str, Any]]:
        if isinstance(node, str):
            # Try to split as "role \"name\""
            role, name = self._split_key(node)
            return {"role": role, "name": name}
        
        if isinstance(node, dict):
            for key, value in node.items():
                role, name = self._split_key(key)
                res: dict[str, Any] = {"role": role, "name": name}
                if isinstance(value, list):
                    res["raw_children"] = value
                elif value is not None:
                    # Single child? Wrap in list
                    res["raw_children"] = [value]
                return res
        
        return None

    def _split_key(self, key: str) -> tuple[str, str]:
        """Splits 'role \"name\"' into (role, name)."""
        key = key.strip()
        # Handle cases where it's just 'role' without "name"
        if ' "' in key:
            parts = key.split(' "', 1)
            role = parts[0].strip()
            name = parts[1].rstrip('"')
            return role, name
        return key, ""
