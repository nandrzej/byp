from byp.engine.tree import AriaTreeProcessor


def test_basic_parsing():
    processor = AriaTreeProcessor()
    snapshot = '- button "Login"'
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
        "frame_id": "main",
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
    assert (
        main_node["children"][1]["ref"] == "@e1"
    )  # heading is not interactive usually, but link is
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


def test_iframe_stitching():
    processor = AriaTreeProcessor()
    main_snapshot = """
- main "Root":
  - iframe "login-frame"
  - button "Cancel"
"""
    frame_snapshot = """
- button "Login"
- textbox "Username"
"""
    frames = {"login-frame": frame_snapshot}
    result = processor.process(main_snapshot, frames=frames)

    # Check tree structure
    main_node = result["tree"][0]
    iframe_node = main_node["children"][0]
    assert iframe_node["role"] == "iframe"
    assert len(iframe_node["children"]) == 2
    assert iframe_node["children"][0]["role"] == "button"
    assert iframe_node["children"][0]["name"] == "Login"

    # Check sequential references
    # Depth-first: Root -> iframe -> button(Login) -> textbox(Username) -> button(Cancel)
    assert iframe_node["children"][0]["ref"] == "@e1"
    assert iframe_node["children"][1]["ref"] == "@e2"
    assert main_node["children"][1]["ref"] == "@e3"

    # Check mappings and frame_id
    assert result["mappings"]["@e1"] == {
        "role": "button",
        "name": "Login",
        "index": 0,
        "frame_id": "login-frame",
    }
    assert result["mappings"]["@e3"] == {
        "role": "button",
        "name": "Cancel",
        "index": 0,
        "frame_id": "main",
    }


def test_positional_iframe_stitching():
    processor = AriaTreeProcessor()
    # Iframes without names
    main_snapshot = """
- main "Root":
  - iframe
  - iframe
"""
    frame0_snapshot = '- button "B0"'
    frame1_snapshot = '- button "B1"'
    frames = {"iframe_0": frame0_snapshot, "iframe_1": frame1_snapshot}
    result = processor.process(main_snapshot, frames=frames)

    # Check sequential references
    # Root -> iframe_0 -> B0 -> iframe_1 -> B1
    assert result["tree"][0]["children"][0]["children"][0]["ref"] == "@e1"
    assert result["tree"][0]["children"][1]["children"][0]["ref"] == "@e2"

    assert result["mappings"]["@e1"] == {
        "role": "button",
        "name": "B0",
        "index": 0,
        "frame_id": "iframe_0",
    }
    assert result["mappings"]["@e2"] == {
        "role": "button",
        "name": "B1",
        "index": 0,
        "frame_id": "iframe_1",
    }
