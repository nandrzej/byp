import pytest
from byp.engine.tree import AriaTreeProcessor

def test_basic_parsing():
    processor = AriaTreeProcessor()
    snapshot = "- button \"Login\""
    result = processor.process(snapshot)
    
    # Check tree structure
    assert result["tree"][0]["role"] == "button"
    assert result["tree"][0]["name"] == "Login"
    assert result["tree"][0]["ref"] == "@e1"
    
    # Check mapping
    assert result["mappings"]["@e1"] == {
        "role": "button",
        "name": "Login",
        "index": 0,
        "frame_id": "main"
    }

def test_duplicate_roles():
    processor = AriaTreeProcessor()
    snapshot = """
- button "Go"
- button "Go"
"""
    result = processor.process(snapshot)
    
    assert result["tree"][0]["ref"] == "@e1"
    assert result["tree"][1]["ref"] == "@e2"
    
    assert result["mappings"]["@e1"]["index"] == 0
    assert result["mappings"]["@e2"]["index"] == 1

def test_nested_structure():
    processor = AriaTreeProcessor()
    snapshot = """
- main "Home":
  - heading "Title"
  - link "Click me"
"""
    result = processor.process(snapshot)
    
    main_node = result["tree"][0]
    assert main_node["role"] == "main"
    assert len(main_node["children"]) == 2
    assert main_node["children"][1]["ref"] == "@e1" # heading is not interactive usually, but link is
    assert result["mappings"]["@e1"]["role"] == "link"

def test_interactive_roles():
    processor = AriaTreeProcessor()
    # "main" and "heading" are not in INTERACTIVE_ROLES
    snapshot = """
- main "Main":
  - heading "H1"
  - button "B1"
  - text "Some text"
  - textbox "Input"
"""
    result = processor.process(snapshot)
    
    # Only button and textbox should have refs
    assert "@e1" in result["mappings"]
    assert "@e2" in result["mappings"]
    assert "@e3" not in result["mappings"]
    
    assert result["mappings"]["@e1"]["role"] == "button"
    assert result["mappings"]["@e2"]["role"] == "textbox"
