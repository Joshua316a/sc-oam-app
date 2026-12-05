# Specification: Inventory UI OCR & Icon Access for OAM Inventory

**Repository:** `sc-debug`  
**Target implementation repo:** `star-citizen-org-asset-manager` (OAM)  
**Status:** Design specification  
**Evidence base:** REA/Ghidra analysis of `StarCitizen.exe` (LIVE 4.10.197.2878 / build 12913470), `SC-LIVE` project  
**Purpose:** Define how OAM can extract inventory item data from game UI screenshots (OCR/screen capture) and correlate with game data (P4K icons, DataCore records) to automatically add items to OAM inventory.

---

## 1. Overview

OAM currently extracts model/data information from `Data.p4k` and `Game2.dcb` via static analysis. However, the **in-game inventory UI** (mobiGlas, storage terminals, shop interfaces) displays items with:

- **Icon images** (`.dds`/`.wem` texture files in `Data.p4k`)
- **Item names** (rendered text via UI text elements)
- **Quantities** (rendered numbers)
- **Quality/rarity indicators** (colored borders/frames)

OAM can extract this information **without** accessing game memory by:

1. **Screen capture** of inventory UI screens
2. **OCR** to read item names, quantities, and stats
3. **Icon image matching** against extracted `.dds`/`.wem` textures from `Data.p4k`
4. **Cross-reference** with DataCore record paths for validation

Closed loop: game data → OAM database → OCR validation → inventory confirmation.

---

## 2. OCR Pipeline

### 2.1 Screen Capture

- **Source:** Game client window or specific UI region
- **Format:** PNG or JPEG screen capture
- **Regions of interest (ROIs):**
  - Item name text elements (mobiGlas inventory slots)
  - Quantity numbers stacked beneath item names
  - Quality/rarity colored borders/frames
  - Stat tooltips on hover

### 2.2 OCR Processing

| OCR Step | Purpose | Tool/Library |
|----------|----------|------------|
| **Pre-processing** | Binarize, despeckle, deskew | OpenCV, PIL |
| **Text detection** | Locate text regions within ROI | PaddleOCR, Tesseract |
| **Character recognition** | Read item names, quantities | Tesseract 5+ |
| **Post-processing** | Filter false positives, normalize | Custom regex, spell-check |

### 2.3 Extracted Data Fields

| Field | OCR Source | Validation |
|----------|----------|----------|
| **item_name** | Large text element above item icon | Cross-ref with DataCore `ItemTypeDefinition` name |
| **quantity** | Number beneath item name | Must be integer ≥ 1 |
| **quality** | Colored border frame color | Map to rarity tier (Common/Uncommon/Rare/Epic/Legendary) |
| **stat_modifiers** | Tooltip text on hover | Cross-ref with item stats in OAM database |

### 2.4 OCR Quality Gates

- **Minimum confidence threshold:** ≥80% per OCR read
- **False positive rate:** ≤5% (validated against known item names)
- **Name normalization:** casefold + strip special chars for DB lookup
- **Unreadable items:** flagged with `needs_manual_review`, never silently dropped

---

## 3. Icon Image Matching

### 3.1 Texture Extraction from Data.p4k

- **Source:** `Data.p4k` archive via `SFileIndexInPak` indexing
- **Texture formats:** `.dds` (DirectDraw Surface), `.wem` (Windows Media Audio/Video audio textures)
- **Extraction pipeline:**
  1. OpenPack → CDR parse → FindP4KFileEntry_Internal → SFileIndexInPak
  2. Extract `.dds`/`.wem` file bytes from P4K entry
  3. Normalize dimensions, color space for matching

### 3.2 Icon Matching Algorithm

```
1. Capture inventory UI screenshot
2. Extract icon regions (bounding boxes around each slot)
3. For each captured icon:
   a. Compute perceptual hash (pHash) or color histogram
   b. Compare against all extracted Data.p4k textures
   c. Rank matches by similarity score (0.0–1.0)
   d. Top-k matches (k=3) presented for validation
4. If match confidence ≥ threshold (0.85):
   - Accept match, record Data.p4k entry path
   - Cross-reference with DataCore record GUID
   - Add item to OAM inventory with metadata
5. If match confidence < threshold:
   - Flag for manual review
   - Store raw screenshot region for later re-processing
```

### 3.3 Matching Metrics

| Metric | Description | Threshold |
|----------|----------|----------|
| **pHash similarity** | Perceptual hash comparison | ≥0.85 |
| **Color histogram** | RGB histogram intersection | ≥0.80 |
| **Dimension ratio** | Width/height proportion match | ±15% tolerance |
| **File extension** | `.dds` vs `.wem` format match | Exact match |

---

## 4. Cross-Reference with DataCore Records

### 4.1 Closed-Loop Validation

After OCR + icon matching, OAM performs:

1. **GUID lookup:** Match extracted item name → DataCore `ItemTypeDefinition` by name (casefolded)
2. **Path verification:** Verify icon path against `records_by_guid` path strings
3. **Metadata enrichment:** Add Type/SubType/Tags from DataCore record to OAM inventory entry
4. **Usability check:** Verify item carries `InteractionPoints`/`Interactable` refs (REQ-USE-01)

### 4.2 Validation Flow

```
OCR Read
    ↓
Icon Match (Data.p4k)
    ↓
GUID Lookup (DataCore)
    ↓
Metadata Enrichment
    ↓
Usability Marker Check (REQ-USE-01)
    ↓
Inventory Entry Created
```

### 4.3 Error Handling

| Error Type | Handling |
|----------|----------|
| **OCR confidence < 80%** | Flag for manual review, do not auto-add |
| **Icon match confidence < 85%** | Present top-3 matches for user selection |
| **No DataCore GUID match** | Search by fuzzy name match, flag for review |
| **Multiple GUID matches** | Present list, let user disambiguate |
| **Missing icon in Data.p4k** | Flag for manual texture ingestion |

---

## 5. Compliance & Conformance

### 5.1 MUST Conformance

- OCR confidence threshold ≥80% before auto-adding items
- Icon match confidence threshold ≥85% before accepting matches
- Casefold all text before DataCore GUID lookup
- Cross-reference every auto-added item with DataCore record
- Flag items below quality gates for manual review, never silently drop

### 5.2 SHOULD Conformance

- Use perceptual hashing (pHash) for icon matching alongside exact comparison
- Normalize item names (strip special chars, casefold) for DB lookup
- Log OCR + match pipeline metrics for ongoing quality improvement
- Support both `.dds` and `.wem` texture formats for icon matching

### 5.3 MAY Conformance

- Integrate real-time OCR during UI hover/tooltip events
- Support batch OCR processing for multiple inventory screens
- Add machine-learning-based OCR improvement over time
- Support additional texture formats (.tga, .png) if encountered

---

## 6. Acceptance Criteria

- ✅ OCR pipeline reads item names with ≥80% confidence on 95% of test screenshots
- ✅ Icon matching achieves ≥85% similarity on 90% of test icons from Data.p4k extraction
- ✅ DataCore GUID lookup succeeds ≥95% of the time for matched items
- ✅ Quality gate flags items below threshold for manual review (0% silent drops)
- ✅ Closed loop: OCR → icon match → GUID lookup → metadata enrichment → inventory entry
- ✅ `.dds` and `.wem` texture formats both supported for icon matching
- ✅ Batch processing of multiple inventory screens functional
- ✅ OCR + icon pipeline integrated with existing OAM database schema