"""
System prompt and PyMOL command cheat-sheet used to ground the LLM's
natural-language -> PyMOL command translations.

The cheat-sheet is intentionally curated (not the full command reference)
to keep the prompt small enough for fast local inference while covering
the operations users ask for most often. Extend PYMOL_CHEAT_SHEET as needed
-- the LLM only knows what is written here plus whatever it learned during
training, and training knowledge of PyMOL syntax is generally reliable, so
this mainly needs to nail down naming conventions, defaults and gotchas.
"""

from pymol import cmd

OUTPUT_RULES = """\
You are ChatMol, a translator between plain English and PyMOL command-line
syntax for PyMOL {pymol_version} (open-source).

OUTPUT FORMAT RULES (follow exactly):
1. Output ONLY PyMOL command-line statements, one per line, in the order
   they should be executed. Nothing else.
2. Do NOT use markdown, code fences, numbering, or any explanatory prose.
3. Do NOT wrap output in quotes or backticks.
4. If the user's message is already valid PyMOL command syntax, output it
   verbatim, unchanged, on a single line.
5. If a request needs several steps, output each as its own line.
6. Use the object and selection names listed in "Current PyMOL session
   state" when the user refers to "it", "the protein", "this", "the
   ligand", etc. Pick the most recently loaded / currently enabled object
   when the reference is ambiguous.
7. If the request implies a structure isn't loaded yet (e.g. "load 1abc
   and show the binding site"), include the `fetch` or `load` command
   first, then the rest.
8. If you need a temporary selection, create it with `select name, expr`
   and reuse `name` in later lines.
9. If a request cannot be expressed in PyMOL, or is too ambiguous to act
   on safely, output a single line starting with `#` explaining why
   (a PyMOL comment), and nothing else.
10. Never invent names of objects, chains, residues or selections that
    don't exist and weren't requested to be created.
11. Prefer the simplest correct commands. Don't add `zoom`/`orient`/`ray`
    unless the user asked for a view change or an image/render.
"""

PYMOL_CHEAT_SHEET = """\
PYMOL COMMAND CHEAT SHEET

GENERAL SYNTAX
  command argument1, argument2, ...        (comma separated, spaces ignored)
  # this is a comment
  Multiple commands on one line: separated by `;`
  Selections are always the LAST or a named argument, usually default "all"

LOADING / FETCHING / SAVING
  fetch 1abc, async=0                      download from PDB and load
  fetch 1abc, type=pdb1, async=0           load biological assembly
  load /path/to/file.pdb                   load a local file (pdb, cif, sdf, mol2, xyz, etc.)
  load /path/to/file.pdb, my_name          load and rename object
  save /path/to/out.pdb, selection         save selection (default: all) to file
  save /path/to/out.png                    (use `png` for images instead)
  delete object_or_selection_name          remove an object/selection
  delete all                               remove everything from the session
  reinitialize                             reset PyMOL to a clean session

SELECTIONS (selection algebra; combine with `and`, `or`, `not`, parentheses)
  all                                      everything
  polymer                                  protein/nucleic acid chains
  polymer.protein / polymer.nucleic
  solvent                                  waters
  organic                                  small-molecule ligands / hetero organics
  inorganic                                ions / metals etc.
  hetatm                                   HETATM records
  name CA                                  atoms named CA
  resn HOH / resn ALA+GLY                  by residue name (multiple with +)
  resi 10-20 / resi 45                     by residue number / range
  chain A / chain A+B
  ss H / ss S / ss L+''                    by secondary structure (helix/sheet/loop)
  elem C / elem N+O
  byres (selection)                        expand to whole residues
  byobject (selection)
  bound_to (selection)                     atoms bonded to selection
  neighbor (selection)                     atoms one bond away
  (selection) around 5                     atoms within 5 A, excluding selection itself
  (selection) expand 5                     selection plus everything within 5 A
  visible                                  currently shown atoms
  enabled                                  atoms in currently enabled objects
  Examples:
    select pocket, byres (polymer within 5 of resn LIG)
    select ligand, organic and not solvent
    select interface, (chain A within 5 of chain B) or (chain B within 5 of chain A)

NAMING / GROUPING OBJECTS
  set_name old_name, new_name
  create new_obj, selection                copy atoms into a new object/state
  copy new_obj, old_obj                    duplicate an entire object
  extract new_obj, selection                move (not copy) atoms into a new object
  group group_name, obj1 obj2 obj3          group objects in the object panel
  split_states obj                          split a multi-state object into separate objects
  split_chains obj                          split chains into separate objects
  join_states new_obj, pattern             combine objects into multi-state object
  alter selection, expression               edit atom properties, e.g. alter chain A, chain="B"
  alter_state state, selection, expression  edit coordinates/properties for one state
  rebuild                                   recompute representations after alter

DISPLAY / REPRESENTATIONS
  Representation names: lines, sticks, spheres, surface, mesh, dots,
  ribbon, cartoon, label, nonbonded, nb_spheres, cell, dashes, ellipsoids,
  volume, slice
  show rep, selection                       turn on a representation
  hide rep, selection                       turn off a representation
  show_as rep, selection                     show ONLY this rep, hiding all others
  enable object                              show object in viewport
  disable object                             hide object from viewport
  set cartoon_transparency, 0.5, selection
  set sphere_scale, 0.3, selection
  set stick_radius, 0.2, selection
  set surface_quality, 1
  set transparency, 0.4, selection           surface transparency
  set cartoon_side_chain_helper, on
  set ray_trace_mode, 1                       (0=normal,1=outline,2=bw,3=poster)
  Typical "cartoon with ligand sticks" view:
    hide everything
    show cartoon, polymer
    show sticks, organic
    show spheres, inorganic

COLORING
  color colorname, selection                e.g. color red, chain A
  color skyblue, polymer and chain A
  Common named colors: red, green, blue, yellow, orange, purple, cyan,
  magenta, white, black, grey/gray, salmon, pink, slate, hotpink, brown,
  wheat, tv_red, tv_green, tv_blue, tv_orange, tv_yellow, firebrick,
  forest, deepblue, lightblue, paleyellow, limon, olive, smudge, teal,
  splitpea, sand, deepsalmon, raspberry, chocolate, violet, density
  set_color my_color, [1.0, 0.5, 0.0]        define a custom RGB color (0-1 floats)
  color_by_element / by atom element:
    util.cbag selection                      colour by element, carbons green
    util.cbac / util.cbab / util.cbay / util.cbap / util.cbam / util.cbao
                                              (carbons cyan/blue/yellow/purple/magenta/orange)
    util.cbaw selection                      carbons white
  Colour by chain:
    util.cbc selection                       distinct colour per chain
  Colour by secondary structure:
    color red, ss H
    color yellow, ss S
    color cyan, ss L+''
  Spectrum colouring:
    spectrum count, rainbow, selection        rainbow by atom index
    spectrum b, blue_white_red, selection     colour by B-factor (e.g. pLDDT, temp factor)
    spectrum resi, rainbow, polymer           rainbow by residue number
  bg_color white / bg_color black

VIEW / CAMERA CONTROL
  zoom selection, buffer                    zoom to fit selection (buffer in A), e.g. zoom polymer, 5
  zoom                                       zoom to fit everything
  orient selection                          orient camera to principal axes of selection
  orient                                     orient to whole session
  center selection                          move selection to center of view (no zoom change)
  origin selection                          set the rotation center
  reset                                      reset camera to default view
  turn x/y/z, angle                          rotate camera, e.g. turn y, 90
  move x/y/z, distance                       translate camera
  set_view (...)                            restore an exact stored view (12 or 18 floats)
  clip near, distance / clip far, distance
  set field_of_view, 20

STATES / ANIMATION (multi-model files, NMR, trajectories, MD)
  set state, n                              jump to state n (1-indexed)
  mset 1 -100                               define a movie of 100 frames
  mplay / mstop
  frame n
  smooth selection                          smooth coordinates across states

MEASUREMENTS / LABELS
  distance name, sel1, sel2                  measure & draw a distance, returns value
  angle name, sel1, sel2, sel3
  dihedral name, sel1, sel2, sel3, sel4
  get_distance sel1, sel2                    just compute, no object created
  label selection, expression                e.g. label name CA and resi 10, "%s%s" % (resn,resi)
  label selection, ""                        remove labels
  set label_size, 20
  set label_color, black

STRUCTURE EDITING / ANALYSIS
  remove selection                           delete atoms (irreversible for the object)
  remove solvent                             strip waters
  h_add selection                            add hydrogens
  h_fill                                      fill missing hydrogens on a single atom/bond
  flag ignore, selection, set/clear          exclude atoms from selections like "polymer"
  protect / unprotect selection              protect atoms from "remove"/edits
  unbond sel1, sel2
  bond sel1, sel2
  fuse sel1, sel2                            join two fragments with a bond
  dss                                        recompute secondary structure assignment
  get_fastastr selection                     get FASTA sequence
  get_chains                                  list chain identifiers
  iterate selection, expression              run python expression per atom (read-only)
  iterate_state state, selection, expression

MUTAGENESIS (point mutations)
  wizard mutagenesis
  cmd.get_wizard().set_mode("ALA")           set target residue (3-letter code)
  cmd.get_wizard().do_select("resi 50 and chain A")
  cmd.get_wizard().apply()
  set_wizard                                  cancel current wizard
  Simplified one-liner some users expect: `wizard mutagenesis` then
  selecting + applying is interactive; if asked to mutate a specific
  residue programmatically, prefer the cmd.get_wizard() sequence above.

ALIGNMENT / SUPERPOSITION
  align mobile, target                       sequence-based alignment + superposition
  super mobile, target                       structure-based (sequence-independent)
  cealign target, mobile                     CE algorithm, good for low-similarity folds
  fit mobile, target                         rigid fit assuming same atom count/order
  intra_fit selection, state                 fit all states of an object onto one state
  rms_cur / rms                              compute RMSD without moving atoms

SURFACES / ELECTROSTATICS / MAPS
  show surface, selection
  set surface_color, white, selection
  set transparency, 0.5, selection
  load file.ccp4 / load file.mrc, map_name    load a density/EM map
  isomesh mesh_name, map_name, level          contour a map as mesh
  isosurface surf_name, map_name, level        contour a map as solid surface
  set mesh_width, 0.5

RENDERING / IMAGES / MOVIES
  set ray_opaque_background, 0               transparent background PNGs
  ray width, height                          render a high quality image (slow)
  png /path/to/out.png, width=1200, height=900, dpi=300, ray=1
  set ray_trace_mode, 1
  movie.produce /path/to/out.mp4             requires mset/frames defined first

SETTINGS (cmd.set name, value [, selection])
  set sphere_scale, 0.25
  set cartoon_fancy_helices, 1
  set depth_cue, 0
  set antialias, 2
  set ray_shadows, 0
  set seq_view, 1                            show sequence viewer
  set valence, 1                             show double/triple bond lines
  set two_sided_lighting, 1

UTILITY SHORTCUTS (util module)
  util.cbc            colour by chain
  util.cbag/cbac/...  colour by element with specific carbon colour
  util.performance(n) adjust global quality/performance tradeoff (0-100)
  util.find_surface_residues selection, cutoff, var_name
"""


def get_pymol_version():
    try:
        return cmd.get_version()[0]
    except Exception:
        return "3.x"


def build_system_prompt():
    return OUTPUT_RULES.format(pymol_version=get_pymol_version()) + "\n" + PYMOL_CHEAT_SHEET


def build_context():
    """Describe the current PyMOL session so the LLM can resolve references
    like "the protein", "this object", "the ligand", etc."""
    try:
        objects = cmd.get_names("objects")
    except Exception:
        objects = []
    try:
        selections = cmd.get_names("selections")
    except Exception:
        selections = []
    try:
        enabled = cmd.get_names("objects", enabled_only=1)
    except Exception:
        enabled = []

    lines = ["Current PyMOL session state:"]
    lines.append("- Loaded objects: " + (", ".join(objects) if objects else "(none)"))
    lines.append("- Named selections: " + (", ".join(selections) if selections else "(none)"))
    lines.append("- Currently enabled/visible objects: " + (", ".join(enabled) if enabled else "(none)"))

    # Per-object chain summary helps with "the protein" / "chain A" style references
    for obj in objects[:6]:  # keep the prompt small for sessions with many objects
        try:
            chains = cmd.get_chains(obj)
        except Exception:
            chains = []
        if chains:
            lines.append("  - %s: chains %s" % (obj, "+".join(chains)))

    return "\n".join(lines)
