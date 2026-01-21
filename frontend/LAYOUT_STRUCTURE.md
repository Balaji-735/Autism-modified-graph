# Layout Structure - Visual Guide

## New Layout Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         PAGE CONTAINER                          │
│                     (max-width: 1280px)                         │
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                        HEADER                             │  │
│  │              Autism Research Chatbot                      │  │
│  │      Compare Graph RAG and Vector RAG side by side       │  │
│  └───────────────────────────────────────────────────────────┘  │
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                    QUERY INPUT                            │  │
│  │  ┌─────────────────────────────────────┐  ┌──────────┐   │  │
│  │  │  Ask a question about autism...     │  │   Ask    │   │  │
│  │  │  [Textarea - 80px height]           │  │ [Button] │   │  │
│  │  └─────────────────────────────────────┘  └──────────┘   │  │
│  └───────────────────────────────────────────────────────────┘  │
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                     RESULTS GRID                          │  │
│  │              (CSS Grid: 2 columns, equal width)           │  │
│  │                                                           │  │
│  │  ┌─────────────────────┐  ┌─────────────────────┐       │  │
│  │  │    GRAPH RAG CARD   │  │   VECTOR RAG CARD   │       │  │
│  │  │  Height: 500px      │  │   Height: 500px     │       │  │
│  │  ├─────────────────────┤  ├─────────────────────┤       │  │
│  │  │ 🔗 Graph RAG        │  │ 💾 Vector RAG       │       │  │
│  │  │ [Header - Fixed]    │  │ [Header - Fixed]    │       │  │
│  │  ├─────────────────────┤  ├─────────────────────┤       │  │
│  │  │ Your question here? │  │ Your question here? │       │  │
│  │  │ [Query Pill - Fixed]│  │ [Query Pill - Fixed]│       │  │
│  │  ├─────────────────────┤  ├─────────────────────┤       │  │
│  │  │ ╔═════════════════╗ │  │ ╔═════════════════╗ │       │  │
│  │  │ ║ Answer text...  ║ │  │ ║ Answer text...  ║ │       │  │
│  │  │ ║                 ║ │  │ ║                 ║ │       │  │
│  │  │ ║ Long response   ║ │  │ ║ Long response   ║ │       │  │
│  │  │ ║ with scrolling  ║ │  │ ║ with scrolling  ║ │       │  │
│  │  │ ║                 ║ │  │ ║                 ║ │       │  │
│  │  │ ║ Sources:        ║ │  │ ║ Sources:        ║ │       │  │
│  │  │ ║ • Source 1      ║ │  │ ║ • Source 1      ║ │       │  │
│  │  │ ║ • Source 2      ║ │  │ ║ • Source 2      ║ │       │  │
│  │  │ ║ ...             ║ │  │ ║ ...             ║ │       │  │
│  │  │ ╚═════════════════╝ │  │ ╚═════════════════╝ │       │  │
│  │  │ [Scrollable Body]   │  │ [Scrollable Body]   │       │  │
│  │  └─────────────────────┘  └─────────────────────┘       │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## Card Structure Breakdown

Each RAG card has three distinct sections:

### 1. Header Section (Fixed - No Scroll)
```
┌─────────────────────────┐
│ 🔗 Graph RAG            │  ← Icon + Title
│ Height: ~60px           │
└─────────────────────────┘
```

### 2. Query Pill Section (Fixed - No Scroll)
```
┌─────────────────────────┐
│ Your question here?     │  ← Current query displayed
│ Height: ~50px           │     (truncated if too long)
└─────────────────────────┘
```

### 3. Response Body (Scrollable Area)
```
┌─────────────────────────┐
│ ▲ Scroll Up             │
│ ║                       ║
│ ║ Answer text...        ║  ← Response content
│ ║                       ║
│ ║ Paragraph 1           ║
│ ║ Paragraph 2           ║
│ ║                       ║
│ ║ Sources Section:      ║  ← Sources with PDF links
│ ║ • Source 1 [PDF]      ║
│ ║ • Source 2 [PDF]      ║
│ ║                       ║
│ ▼ Scroll Down           │
└─────────────────────────┘
Height: ~390px (scrollable)
```

## Responsive Layout

### Desktop (>1024px)
```
┌────────────────────────────────┐
│           Header               │
│         Query Input            │
├──────────────┬─────────────────┤
│  Graph RAG   │   Vector RAG    │  ← Side by side
│   Card       │     Card        │
└──────────────┴─────────────────┘
```

### Mobile (<1024px)
```
┌─────────────────────┐
│      Header         │
│    Query Input      │
├─────────────────────┤
│    Graph RAG        │  ← Stacked
│      Card           │
├─────────────────────┤
│    Vector RAG       │
│      Card           │
└─────────────────────┘
```

## Key Measurements

| Element | Desktop | Mobile |
|---------|---------|--------|
| Page Max Width | 1280px | 100% |
| Card Height | 500px | 450px |
| Header Height | ~60px | ~60px |
| Query Pill Height | ~50px | ~50px |
| Scrollable Body | ~390px | ~340px |
| Query Input Height | 80px | 80px |
| Grid Gap | 24px | 24px |

## CSS Classes Reference

### Layout Classes
- `.page-container` - Main page wrapper
- `.page-content` - Content container (max-width)
- `.page-header` - Header section
- `.query-section` - Query input area
- `.results-grid` - Two-column grid container

### Card Classes
- `.rag-card` - Card container (fixed height)
- `.rag-card-header` - Header section (fixed)
- `.rag-card-query` - Query pill section (fixed)
- `.rag-card-body` - Scrollable content area

### Content Classes
- `.answer-text` - Response text
- `.sources-section` - Sources container
- `.source-item` - Individual source card
- `.loading-state` - Loading spinner
- `.empty-state` - Empty state message

## Color Scheme

```css
Background: Linear gradient (light gray to white)
Cards: White (#FFFFFF)
Border: Light gray (hsl(var(--border)))
Primary: Blue (hsl(var(--primary)))
Text: Dark gray (hsl(var(--foreground)))
Muted: Light gray (hsl(var(--muted-foreground)))
```

## Scroll Behavior

✅ **DO SCROLL:**
- Response body content (`.rag-card-body`)
- Long answer text
- Sources section

❌ **DON'T SCROLL:**
- Page header
- Query input
- Card headers
- Query pills
- Page container

## States

### Empty State
- Displayed when no query has been submitted yet
- Shows "Ask a question to see results"

### Loading State
- Displayed while API is processing
- Shows animated spinner + "Processing..."

### Response State
- Displays answer text + sources
- Scrollable if content exceeds card height
