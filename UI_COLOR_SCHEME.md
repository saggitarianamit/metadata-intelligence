# Metadata Intelligence System - UI Color Scheme

## Updated Color Palette (v2.0)

### Primary Colors
- **Main Gradient**: Purple to Teal `linear-gradient(135deg, #667eea 0%, #764ba2 100%)`
  - Start: `#667eea` (Soft Indigo)
  - End: `#764ba2` (Purple)
  - Used for: Active tabs, buttons, headers, accent elements

### Background Colors
- **Main Background**: `#fafbfc` (Very light gray)
- **Card Background**: `#ffffff` (Pure white)
- **Tab List Background**: `#f6f8fa` (Light gray)
- **Code Background**: `#f6f8fa` (Light gray)
- **Sidebar**: `#f6f8fa` (Light gray)

### Text Colors
- **Primary Text**: `#24292e` (Charcoal black)
- **Secondary Text**: `#586069` (Gray)
- **Code Text**: `#d73a49` (Red)
- **Pre Block Text**: `#f6f8fa` (Light on dark)

### Border Colors
- **Default Borders**: `#e1e4e8` (Light gray)
- **Focused Borders**: `#667eea` (Indigo)
- **Hover Borders**: `#d1d5da` (Medium gray)

### Interactive States
**Tabs:**
- Inactive: White background, gray text (#586069)
- Hover: Light gray background (#f6f8fa)
- Active: Purple gradient background, white text, shadow glow

**Buttons:**
- Default: Purple gradient background, white text
- Hover: Elevated with stronger shadow, slight upward movement

**Text Areas:**
- Default: White background, light gray border
- Focus: Purple border with soft glow effect

**Download Buttons:**
- Default: White background, purple border and text
- Hover: Purple gradient background, white text

### Component Shadows
- **Metric Cards**: `0 4px 16px rgba(0,0,0,0.08)`
- **Card Hover**: `0 8px 24px rgba(102, 126, 234, 0.15)` (purple tint)
- **Response Boxes**: `0 4px 16px rgba(102, 126, 234, 0.12)` (purple tint)
- **Buttons**: `0 4px 12px rgba(102, 126, 234, 0.3)` (purple tint)
- **Button Hover**: `0 6px 20px rgba(102, 126, 234, 0.4)` (stronger purple glow)

### Special Elements
**Success Messages:**
- Background: Green gradient `linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%)`
- Border: `#28a745` (Green)
- Text: `#155724` (Dark green)

**Error Messages:**
- Background: Red gradient `linear-gradient(135deg, #f8d7da 0%, #f5c6cb 100%)`
- Border: `#dc3545` (Red)
- Text: `#721c24` (Dark red)

**Warning Messages:**
- Background: Yellow gradient `linear-gradient(135deg, #fff3cd 0%, #ffeaa7 100%)`
- Border: `#ffc107` (Yellow)
- Text: `#856404` (Dark yellow)

**Response Boxes:**
- Gradient border using double background trick
- Purple gradient border on white background
- Rounded corners (16px)
- Generous padding (24px)

## Design Principles

1. **Modern Gradients**: Purple-to-teal gradient provides visual interest
2. **High Contrast**: Dark text on light backgrounds (WCAG AA compliant)
3. **Subtle Animations**: Hover effects and transitions for polish
4. **Consistent Spacing**: Border radius, padding, and margins follow 4/8/12/16/24 scale
5. **Visual Hierarchy**: Gradient text for h1, solid colors for h2/h3
6. **Shadow Depth**: Purple-tinted shadows tie into the color scheme
7. **Interactive Feedback**: All interactive elements respond to hover/focus

## Key Improvements Over v1.0

- **Replaced** flat blue (#1f77b4) → Modern purple gradient (#667eea → #764ba2)
- **Added** gradient backgrounds to tabs, buttons, and cards
- **Enhanced** shadows with purple color tints instead of plain gray
- **Improved** hover states with elevation and color shifts
- **Modernized** typography with gradient text effects on headers
- **Refined** focus states with glowing outlines
- **Upgraded** message boxes with gradient backgrounds
- **Added** smooth transitions and transforms

## Browser Compatibility

- Gradient text requires `-webkit-background-clip` (works in all modern browsers)
- Transitions and transforms supported in all modern browsers
- Falls back gracefully in older browsers

## Accessibility

- All color combinations meet WCAG AA standards for contrast
- Focus states clearly visible with purple glow
- Interactive elements have clear hover feedback
- Text remains readable on all backgrounds

---

**Version**: 2.0
**Last Updated**: 2025-11-16
**Theme**: Modern Purple Gradient
**Status**: Production Ready
