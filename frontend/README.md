# Frontend - 5-Agent Requirements Processing

This directory contains the frontend web application for the 5-Agent Requirements Processing system.

## Files

- `index.html` - Main application interface with enhanced PDF formatting
- `auth.html` - Authentication page for user login/registration  
- `debug.html` - Debug interface for testing (if exists)

## Features

### Enhanced PDF Formatting ✨
The main application now includes advanced PDF formatting capabilities:

- **Markdown Support**: Properly renders `**bold**`, `*italic*`, and `` `code` `` formatting
- **Headers**: Supports `# ## ###` header levels with appropriate font sizing
- **Lists**: Renders bullet points (`-`) and numbered lists (`1.`)
- **Code Blocks**: Displays code blocks with monospace font and background
- **Error Handling**: Graceful fallback to plain text if formatting fails

### 5-Agent Processing Pipeline
1. **Problem Analysis Agent** - Analyzes scope & context
2. **Stakeholder & Use Case Agent** - Identifies who & how  
3. **Requirements Extraction Agent** - Extracts functional needs
4. **Requirements Refinement Agent** - Polishes & organizes
5. **Enhanced Validation Agent** - Multi-component validation with intelligent scoring

### Validation Modes
- **Moderate** - Balanced validation (recommended)
- **Strict** - Rigorous feasibility checking
- **Lenient** - Creative and speculative requirements allowed

## Usage

1. Open `index.html` in a web browser
2. Enter your problem statement
3. Select validation mode
4. Click "Process with 5 AI Agents"
5. Download results as formatted PDF

## Testing

Add `?test=true` to the URL to enable PDF formatting tests:
```
file:///path/to/index.html?test=true
```

This will show a "🧪 Test PDF Formatting" button to validate markdown parsing functionality.