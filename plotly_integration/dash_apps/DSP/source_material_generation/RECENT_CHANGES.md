# Source Material Generation - Recent Changes

## Summary of Updates

### 1. ✅ Bulk Entry is Now Default Mode
- The app now opens with **Bulk Entry** mode selected by default
- Users can still switch to Single Entry mode if needed
- Files modified: `layout.py`

### 2. ✅ DN Column Added to Bulk Table
- **DN column** is now the **first column** (leftmost) in the bulk entry table
- Shows "Auto-generated" initially
- Automatically updates with actual DN number (e.g., "DN123") after successful save
- DN column is styled in **blue bold text** for visibility
- Non-editable to prevent user modification
- Files modified: `components/tables.py`

### 3. ✅ Enhanced Save Notification System
The bulk save operation now provides **multiple levels of feedback**:

#### Immediate Feedback (When Button Clicked):
- Button text changes to "Saving..."
- Button is disabled during save
- Blue loading alert appears: "Processing your request... This may take a moment."

#### Completion Feedback:
1. **Success Modal** - Large modal dialog showing:
   - Green success icon and title
   - List of all saved items with their SM ID, DN number, and PD sample ID
   - Example: "Row 1: SM123 (DN456, PD789)"
   - Info message that DN numbers were updated in the table

2. **Partial Success Modal** - Shows:
   - Warning icon and title with counts
   - Separate lists for successful and failed saves
   - Detailed error messages for failed items

3. **Error Modal** - Shows:
   - Red error icon and title
   - List of all errors with specific row numbers

4. **Top Banner Alert** - Additionally shows a colored alert banner:
   - Green for complete success
   - Yellow for partial success
   - Red for complete failure
   - Auto-dismisses after 8 seconds (for success)

### 4. ✅ Project ID Field Available
- Project ID is already available as the second column in the bulk entry table
- Required field for all entries
- Fully editable

## Files Created/Modified

### New Files:
- `callbacks/bulk_entry.py` - Complete bulk entry callback logic with notifications

### Modified Files:
- `layout.py` - Default mode changed to bulk
- `entry_mode_layouts.py` - Added modal and loading components
- `components/tables.py` - Added DN column to bulk table
- `callbacks/__init__.py` - Registered new bulk entry callbacks

## User Experience Flow

1. **User opens app** → Sees bulk entry mode by default
2. **User fills in table rows** → DN column shows "Auto-generated"
3. **User clicks "Save All Source Materials"**:
   - Button immediately shows "Saving..." with disabled state
   - Blue loading alert appears
4. **Save completes**:
   - Large modal pops up with detailed results
   - Top banner alert also appears
   - DN column in table updates with actual DN numbers
   - Button re-enables
5. **User clicks "Close" on modal** → Modal closes, can continue working

## Validation Features

- "Validate All" button checks entries before saving
- Shows specific errors for each row
- Required fields: Project ID, SM Name
- Optional warnings for missing vessels/samples

## Technical Details

- Uses Django transactions for data integrity
- Auto-generates SM IDs, DN numbers, and PD sample IDs
- Links samples, process steps, and DNs automatically
- Handles comma-separated vessel/sample lists
- Handles comma-separated process steps
- Updates table data after successful saves
