# Design Document

## Overview

The PDF formatting improvement feature will enhance the existing `downloadSRSPDF()` function to properly render markdown formatting instead of displaying raw markdown syntax. The solution will implement a markdown parser that converts common markdown elements to appropriate jsPDF formatting calls.

## Architecture

The solution will follow a modular approach with these key components:

1. **Markdown Parser Module**: Parses markdown text and identifies formatting elements
2. **PDF Formatter Module**: Converts parsed markdown elements to jsPDF formatting calls
3. **Enhanced Text Renderer**: Replaces the current `addWrappedText()` function with markdown-aware rendering
4. **Fallback Handler**: Gracefully handles parsing errors and unsupported markdown

## Components and Interfaces

### 1. Markdown Parser (`MarkdownParser`)

```javascript
class MarkdownParser {
  static parseText(text) {
    // Returns array of text segments with formatting metadata
    // Example: "**bold** text" -> [{text: "bold", bold: true}, {text: " text", bold: false}]
  }
  
  static parseHeaders(text) {
    // Identifies header levels (# ## ###)
  }
  
  static parseLists(text) {
    // Identifies bullet points and numbered lists
  }
  
  static parseCodeBlocks(text) {
    // Identifies inline code (`code`) and code blocks
  }
}
```

### 2. PDF Formatter (`PDFFormatter`)

```javascript
class PDFFormatter {
  constructor(pdf, pageSettings) {
    this.pdf = pdf;
    this.pageSettings = pageSettings;
  }
  
  renderFormattedText(parsedSegments, x, y, maxWidth) {
    // Renders text segments with appropriate formatting
    // Returns new Y position after rendering
  }
  
  renderHeader(text, level, x, y, maxWidth) {
    // Renders headers with appropriate font sizes
  }
  
  renderList(items, x, y, maxWidth) {
    // Renders bulleted or numbered lists
  }
  
  renderCodeBlock(text, x, y, maxWidth) {
    // Renders code with monospace font and background
  }
}
```

### 3. Enhanced Text Renderer

The current `addWrappedText()` function will be replaced with `addMarkdownText()`:

```javascript
function addMarkdownText(text, baseFontSize = 10, options = {}) {
  // Parse markdown elements
  // Apply appropriate formatting
  // Handle page breaks
  // Update currentY position
}
```

## Data Models

### Parsed Text Segment
```javascript
{
  text: string,           // The actual text content
  bold: boolean,          // Bold formatting
  italic: boolean,        // Italic formatting
  code: boolean,          // Inline code formatting
  fontSize: number,       // Font size override
  type: 'text'|'header'|'list'|'code-block'
}
```

### Formatting Options
```javascript
{
  baseSize: number,       // Base font size
  headerSizes: object,    // Font sizes for different header levels
  codeFont: string,       // Font family for code
  listIndent: number,     // Indentation for lists
  spacing: object         // Line and paragraph spacing
}
```

## Error Handling

1. **Parsing Errors**: If markdown parsing fails, fall back to displaying original text
2. **Rendering Errors**: Log errors and continue with basic text rendering
3. **Font Errors**: Fall back to default fonts if custom fonts fail to load
4. **Page Overflow**: Implement proper page break handling for complex formatted content

## Testing Strategy

### Unit Tests
- Test markdown parsing for various syntax combinations
- Test PDF formatting output for different text segments
- Test error handling for malformed markdown
- Test page break handling with formatted content

### Integration Tests
- Test complete PDF generation with mixed markdown content
- Test fallback behavior when parsing fails
- Test performance with large documents containing extensive formatting

### Manual Testing
- Generate PDFs with various markdown combinations
- Verify visual output matches expected formatting
- Test edge cases like nested formatting and special characters

## Implementation Details

### Supported Markdown Elements (Phase 1)
- **Bold text**: `**text**` or `__text__`
- *Italic text*: `*text*` or `_text_`
- `Inline code`: `` `code` ``
- Headers: `# ## ### #### ##### ######`
- Bullet lists: `- item` or `* item`
- Numbered lists: `1. item`

### Font Size Mapping
- H1: 18pt (bold)
- H2: 16pt (bold)  
- H3: 14pt (bold)
- H4: 12pt (bold)
- H5: 11pt (bold)
- H6: 10pt (bold)
- Body text: 10pt
- Code: 9pt (monospace)

### Styling Rules
- Headers: Bold with increased spacing above/below
- Code: Monospace font with light gray background
- Lists: Proper indentation and bullet/number formatting
- Bold/Italic: Applied using jsPDF font weight/style settings

### Performance Considerations
- Parse markdown once per text block, not per line
- Cache parsed results for repeated content
- Optimize regex patterns for common markdown elements
- Implement efficient page break calculations

### Browser Compatibility
- Use ES6+ features with fallbacks for older browsers
- Test with different jsPDF versions
- Ensure consistent rendering across browsers