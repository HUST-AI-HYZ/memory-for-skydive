"""Takes all commands out of the keyboard shortcuts and leaves the keys of the window manager.   usage: keys.py <from> <to>"""
import sys, xml.etree.ElementTree as ET

t = ET.parse(sys.argv[1]); c = next(p for p in t.getroot() if p.get("name") == "commands")
for part in list(c): c.remove(part)
ET.SubElement(ET.SubElement(c, "property", name="custom", type="empty"), "property", name="override", type="bool", value="true"); t.write(sys.argv[2], encoding="UTF-8", xml_declaration=True)
