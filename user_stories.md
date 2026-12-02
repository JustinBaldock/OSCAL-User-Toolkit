# OSCAL User Toolkit — User Stories

Lightweight backlog of who uses this tool, what they need to do, and why.
Referenced when designing or changing features so decisions are grounded in
an actual workflow rather than the schema alone.

**Format:** `As a [role], I want to [action], so that [benefit].`
Each story lists a few concrete acceptance criteria — enough to check a
feature against, not a full spec.

---

## Roles

Roles referenced by stories below. Add to this list as new personas come up.

- **System Owner** — accountable for a system's security posture; assembles
  and maintains its SSP; the primary user of this toolkit today.
- **Application User** — anyone running the toolkit day to day, regardless
  of which editor tab they work in; cares about the app itself being
  convenient across sessions (workspace continuity, display preferences),
  as distinct from the OSCAL content they're producing.
- **System Auditor** — reviews a system's SSP and plans/conducts its
  assessment; needs the SSP's documentation and full coverage of its
  components, capabilities, and selected controls before assessing.
- **Organisation User** — works within a large organisation that maintains
  shared component/capability libraries at a parent-org or parent-network
  level; builds SSPs for smaller systems that inherit from that shared
  library rather than defining everything from scratch each time.

---

## Catalog & Profile Selection

### US-1: Select a catalog and profile for the system to meet

**As a** System Owner,
**I want to** load a control catalog and a profile (control baseline) for my system,
**so that** the rest of my work (components, capabilities, SSP) is scoped to the right set of controls.

**Acceptance criteria:**
- Can open a catalog file and see its controls in the Catalog Viewer.
- Can open a profile file and see it filter the catalog down to the applicable control baseline.
- The loaded catalog/profile drives which controls are selectable elsewhere (Component Editor, Capability Editor, SSP Editor Section 8/9).
- **Status: implemented — mechanism changed.** Opening/clearing a catalog/profile now happens in the Data Sources tab (`data_sources_tab.py`), which browses the configured Library's `catalogs/`/`profiles/` subfolders and can still browse elsewhere for anything outside the library — the toolbar's old "Open Catalog"/"Open Profile"/"Clear Profile" buttons were removed. Only one catalog and one profile are active at a time, same as before (see `todo.md` §5 for the still-open multi-catalog question, and US-15 below for the Library-editor multi-catalog support that is implemented).

---

## Components & Capabilities

### US-2: Create or update components and capabilities

**As a** System Owner,
**I want to** create and edit components (and group them into capabilities) with their control implementations,
**so that** I have a reusable record of how each part of my system meets its controls.

**Acceptance criteria:**
- Can create a new component, or edit an existing one, with type, description, purpose, protocols, and control implementations.
- Can group components into a capability and have it inherit member components' control responses.
- Components and capabilities can be saved/loaded independently of any one SSP.

---

## Component & Capability Inheritance (Large Organisations)

### US-12: Build an SSP for a small network by inheriting components/capabilities from the parent organisation

**As an** Organisation User,
**I want to** import components and capabilities maintained at the parent-organisation or parent-network level into my system's SSP, then edit and save my own copy scoped to my system,
**so that** I don't have to redefine shared infrastructure (e.g. a common firewall, identity provider, or logging service) from scratch for every small system, while still being able to tailor the imported copy to what's actually true for my system.

**Acceptance criteria:**
- Can import one or more components from a shared Library into the current system's own folder, as independent editable copies.
- Can import a capability (and its member components) from the Library into the current system's folder the same way.
- Once imported, the component/capability becomes an independent, editable copy scoped to this system — editing it does not alter the Library's source file, and re-importing the same source doesn't silently overwrite an already-imported local copy.
- The SSP, Assessment Plan, and POA&M editors all pick up whatever components/capabilities exist in the current system's folder, so inherited coverage shows up without manual re-entry in each tab.
- **Status: implemented.** Component Editor and Capability Editor have a "📚 Import from Library" button (`_import_from_library()` in `component_tab.py`/`capability_tab.py`) that copies a file from the configured Library folder into `<current system folder>/components/` or `.../capabilities/`, skipping any file already imported so local edits aren't clobbered, then loads the copy for editing. The "current system folder" is the folder containing the active workspace manifest (`app.get_system_folder()`) — a workspace must be open/saved first. The SSP Editor's Section 8 now has "🔄 Sync from System Folder" (`_sync_from_system_folder()`), which reads every file in that folder and imports it into the SSP — closing the loop from Library → system folder → SSP (see design document §10.15). Assessment Plan and POA&M both show read-only Components/Capabilities panes sourced from the referenced SSP file (see US-10), giving them visibility into whatever was inherited, without a write path of their own.

### US-14: Maintain the Library's master components and capabilities

**As an** Organisation User,
**I want to** create and edit the component and capability definitions that live in the shared Library,
**so that** Application Users and System Owners always have an up-to-date, correct set of building blocks to import into their own systems (see US-12) — the Library is only as useful as whoever maintains it.

**Acceptance criteria:**
- Can create a new component/capability directly in the Library's `components/`/`capabilities/` folders, or open an existing Library file and edit it, distinct from editing a copy already imported into a system.
- Saving an edited Library master doesn't require it to be attached to any one system — it's a standalone, reusable definition.
- There's a clear, discoverable way to tell whether the file currently open in Component/Capability Editor is the Library's shared master or a system's own local copy, so an Organisation User doesn't accidentally edit one when they meant the other.
- **Status: implemented.** A new **Organisation** tab (between Data and System Overview) has dedicated "⚙ Library Components" and "🔗 Library Capabilities" editors — second instances of `ComponentTab`/`CapabilityTab` with a new `library_mode=True` flag (see design document §10.20) that locks them to `library/components/`/`library/capabilities/`: no Open File(s)/Open Folder/Import from Library, auto-loads every file in the Library on open and via "🔄 Refresh from Library," and saves write back with no location prompt (a new `_component_paths`/`_capability_paths` map remembers where each item came from; a new item auto-names into the Library). A teal hint banner explains the purpose and that edits don't auto-propagate to systems that already imported a copy. A "📥 Add File to Library" button is the one controlled way to bring an external file in. Since these are separate tab instances entirely, there's no ambiguity about which one you're editing — the tab itself answers that, rather than needing an in-editor indicator. Per-component version history using OSCAL's native `metadata.revisions[]` is now also **implemented** for components (design document §10.21, `todo.md` §1), so a normal user can see whether the Library's copy of a component has been updated since their system last imported it. **Not yet done**: the same for capabilities, which still use shared tab-level version state with no revision history.

The Library itself now ships with 124 example components covering every OSCAL component type and 11 example capabilities (see design document §11) — populated specifically to give an Organisation User a realistic, comprehensive starting point to maintain and extend, rather than a handful of illustrative examples.

### US-15: Edit Library components to support multiple catalogues, not just the ISM

**As an** Organisation User,
**I want to** edit a Library component so its control responses can reference more than one catalogue (e.g. the ISM and NIST SP 800-53),
**so that** a single shared component (e.g. "AWS" or "SSH") can serve every system that imports it, regardless of which regulatory framework that system is assessed against — without needing a separate near-duplicate copy of the component per framework.

**Acceptance criteria:**
- When a profile that imports more than one catalogue is loaded, the Library Component and Capability Editors' control lists show controls from every loaded catalogue, not just one.
- A component/capability can hold responses against controls from different catalogues at once, and each response is saved against the catalogue it actually came from.
- Saving still produces schema-valid OSCAL output — a component with multi-catalogue responses is not a special case the schema rejects.
- **Status: implemented.** `get_resolver()` (`app.py`) is wired into the Library Component and Capability Editors only (not the System Overview editors — see the note on scope below): when the loaded profile's `imports[]` pulls in more than one catalogue, `ComponentTab._get_profile_controls()`/`CapabilityTab._get_controls()` combine controls from every loaded catalogue, tagging each row `[source_filename]` so it's clear which catalogue a control came from. A new `ctrl_response_sources` dict records which catalogue each individual response's control came from; `build_component_oscal_entry()`/`CapabilityTab._build_oscal_document()` group responses by that source and emit one `control-implementations` block per catalogue — confirmed directly against `oscal_component_schema.json` that this is schema-native (the array has no maximum, and each block carries its own required `source`), not a workaround. `library/components/service_ssh.json`, `policy_privacy.json`, `service_learning_management_system.json`, `software_drupal.json`, `software_django.json`, and `service_aws.json` were all converted to this pattern (ISM + NIST SP 800-53 rev5 responses on the same component) as real examples. See design document §10.24 for the full design, including why System Overview's own editors were deliberately left out of scope (they stay tied to whatever single catalogue/profile is loaded for one system) and how a control-ID collision across catalogues is handled.

---

## Multi-Network Dashboard (Large Organisations)

### US-13: See summaries across multiple networks' SSPs, Assessment Results, and POA&Ms at once

**As an** Organisation User,
**I want to** open the Dashboard and load multiple SSPs, Assessment Results, and POA&Ms — one set per network — and see a summary across all of them at once,
**so that** I can understand how the organisation as a whole is tracking (compliance posture, assessment currency, risk, POA&M health) rather than only being able to see one network at a time.

**Acceptance criteria:**
- Can add more than one SSP/AP/AR/POA&M document to the Dashboard, not just whatever happens to be the single currently-open file in each editor tab.
- The Dashboard shows a per-network summary card (or row) for each loaded network, plus an organisation-wide rollup (e.g. total open risks, POA&Ms overdue, systems not yet assessed).
- Adding or removing a network's documents from the Dashboard doesn't require closing/reopening them in the SSP/AP/AR/POA&M editor tabs.
- **Status: implemented — as a separate tab, not the existing Dashboard.** Rather than teach `dashboard_tab.py` to hold multiple networks (it stays exactly as it was: single-document, reading the live editor tabs), a new **🌐 All Systems** tab (`all_systems_tab.py`) reads directly from disk instead: it scans a configured **Systems folder** (`settings.py`, one subfolder per system, each with its own workspace manifest) and shows a per-system row (controls required, controls applied, compliance %, open risks, POA&M overdue, last assessed) plus an organisation-wide rollup. **Controls Required**/**Controls Applied** were added later (design document §10.36) — the profile's selection size versus how many controls actually have a recorded response in the SSP. This resolves the acceptance criteria above without needing "add this network's documents to the Dashboard" as its own action — a system is included automatically just by having a subfolder in the Systems folder, and removed by taking it out. See design document §10.19.

---

## System Security Plan

### US-3: Produce an SSP for system auditors

**As a** System Owner,
**I want to** assemble a System Security Plan and export it as both a Word document and OSCAL JSON,
**so that** I can give it to system auditors in a form they can read (docx) and a form other tools can validate/ingest (JSON).

**Acceptance criteria:**
- Can build up all SSP sections (system characteristics, boundary, network architecture, data flow, information types, roles, parties, components, control implementations, etc.) referencing the catalog/profile from US-1 and the components/capabilities from US-2.
- Can export the SSP as a `.docx` file that reads cleanly for a human auditor.
- Can save the SSP as OSCAL-conformant JSON that validates against the bundled OSCAL schema (1.2.3 by default).

---

## Assessment Results & Plan of Action and Milestones (POA&M)

### US-6: Open and read assessment results

**As a** System Owner,
**I want to** open an Assessment Results file and read its findings and observations,
**so that** I know what problems an assessor identified and need to be addressed.

**Acceptance criteria:**
- Can open an existing Assessment Results (`.json`) file.
- Findings, observations, and risks are readable in the Assessment Results tab, not just raw JSON.
- **Status: implemented.** `ar_tab.py` already supports opening and displaying Assessment Results files.

### US-7: Create a POA&M in response to an assessment result

**As a** System Owner,
**I want to** create a Plan of Action and Milestones (POA&M) that responds to findings from an Assessment Result,
**so that** I have a documented remediation plan for each identified problem, tied back to the finding it addresses.

**Acceptance criteria:**
- Can create POA&M items (weaknesses/risks, remediation milestones, target dates) in the POA&M Editor.
- Each POA&M item can reference the assessment finding/observation it responds to.
- **Status: partially implemented.** `poam_tab.py` supports creating and editing POA&M items and saving/opening POA&M JSON, but there is no current linkage step that lets a user open an Assessment Result and generate or cross-reference POA&M items directly from its findings — POA&M items are created independently today.

### US-8: Provide a POA&M to a system auditor to show remediation progress

**As a** System Owner,
**I want to** export my POA&M as both a Word document and OSCAL JSON,
**so that** I can give a system auditor evidence of progress fixing identified problems, in a form they can read (docx) and a form other tools can validate/ingest (JSON).

**Acceptance criteria:**
- Can save the POA&M as OSCAL-conformant JSON that validates against the bundled OSCAL schema (1.2.3 by default).
- Can export the POA&M as a `.docx` file that reads cleanly for a human auditor.
- **Status: partially implemented.** POA&M JSON save/open exists (`poam_tab.py`), but there is no `build_poam_docx()` equivalent to `build_ssp_docx()` yet — POA&M docx export does not exist.

---

## Assessment Planning (System Auditor)

### US-9: Load an SSP to view system documentation

**As a** System Auditor,
**I want to** load a System Security Plan and read its documentation,
**so that** I understand the system I'm assessing — its boundary, network architecture, components, capabilities, and control implementations — before planning the assessment.

**Acceptance criteria:**
- Can open an existing SSP (`.json`) file and browse its sections in the SSP Editor.
- All SSP sections (system characteristics, boundary, network architecture, VLANs, data flow, information types, roles, parties, components, control implementations, etc.) are readable, not just raw JSON.
- **Status: implemented.** `ssp_tab.py` already supports opening and displaying a saved SSP.

### US-10: Create an assessment plan covering all components, capabilities, and selected controls

**As a** System Auditor,
**I want to** create an Assessment Plan that references the system's SSP and covers every one of its components and capabilities, addressing every control selected for the system,
**so that** the assessment plan has complete coverage — nothing in the system's boundary or control baseline is left unassessed.

**Acceptance criteria:**
- Can reference an SSP by href in the Assessment Plan (Section 2 — SSP Reference).
- The Assessment Plan can be populated with every component from the referenced SSP.
- The Assessment Plan can be populated with every capability from the referenced SSP.
- The Assessment Plan can be populated with every control ID selected for the system, and clearly shows/tracks which of those controls are still outstanding.
- **Status: partially implemented.** `ap_tab.py` has "🔄 Refresh from SSP" to pull components from the referenced SSP's file (Section 2a), plus a new read-only Capabilities pane (Section 2b) populated from the same parsed SSP's `capabilities_used` list — name only, since OSCAL's SSP schema has no native capabilities structure to recover member components from outside the toolkit's own state (see design document §10.15). "📋 Load IDs from profile" populates control IDs from the app's currently loaded profile (now set via the Data Sources tab), and still draws from whichever profile happens to be currently active rather than specifically the control set recorded against the referenced SSP itself — worth checking these two sources always agree before treating control coverage as complete.

### US-11: Open/save assessment results referencing the assessment plan, with full observations/risks/findings

**As a** System Auditor,
**I want to** open and save an Assessment Results file that references the Assessment Plan it was performed against, and records every observation, risk, and finding I identified,
**so that** the assessment results are traceable back to the plan that scoped them and give a complete account of what I found during the assessment.

**Acceptance criteria:**
- Can open an existing Assessment Results (`.json`) file and save changes back to it.
- The Assessment Results reference the Assessment Plan they were performed against (import-ap href).
- Can record observations, risks, and findings, and every one recorded is shown — nothing captured during the assessment is hidden or lost.
- Findings can relate back to specific observations and risks, so the connection between "what was found," "what risk it represents," and "what conclusion was drawn" is preserved, not just a flat list of unrelated entries.
- **Status: implemented.** `ar_tab.py` already supports opening/saving Assessment Results, an Assessment Plan reference (Section 2, `import_ap`), and full observation/risk/finding tracking (Sections 3–5) with findings able to relate to specific observations and risks.

---

## Application Preferences & Session Continuity

### US-4: Save and reopen a workspace, including its theme

**As an** Application User,
**I want to** save a workspace file that records all my currently open files and my light/dark theme choice at the time of saving,
**so that** opening that workspace file later reopens every file into the correct tabs *and* switches the app to whichever theme I was using when I saved it — without manually reopening each file or reselecting the theme.

**Acceptance criteria:**
- Saving a workspace captures every file currently open across all tabs, plus the active theme (light/dark).
- Opening a saved workspace file reopens every one of those files into the correct tabs.
- Opening a saved workspace file also switches the app's theme to whatever was active when that workspace was saved.
- The theme is workspace-scoped, not a standalone global app preference — a different workspace file can carry a different saved theme.
- **Status: partially implemented.** Save/Open Workspace already exists (`app.py` `_save_workspace()` / `_open_workspace()`, `WorkspaceTab`, `build_workspace_manifest()` / `load_workspace_manifest()` in `models.py`) and correctly reopens files. The theme is not yet part of the saved manifest, and opening a workspace does not currently change the active theme — `set_theme()` only mutates the in-memory `COLORS` dict for the running session.

---

## Backlog (not yet written as full stories)

- System Auditor exporting Assessment Results as docx (mirrors the SSP/POA&M docx-for-auditor pattern in US-3/US-8, but not yet requested for Assessment Results).
