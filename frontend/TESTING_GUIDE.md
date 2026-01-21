# Testing Guide - Frontend Layout Redesign

## Quick Start

1. **Install dependencies** (if not already done):
   ```bash
   cd frontend
   npm install
   ```

2. **Start the development server**:
   ```bash
   npm run dev
   ```

3. **Open your browser**:
   Navigate to `http://localhost:3000`

4. **Ensure backend is running**:
   - Backend should be running on `http://localhost:8000`
   - Neo4j should be running for Graph RAG
   - Vector database should be populated for Vector RAG

## Visual Test Checklist

### ✅ Layout Structure
- [ ] Page is centered with max-width ~1280px
- [ ] Header displays "Autism Research Chatbot"
- [ ] Subtitle displays "Compare Graph RAG and Vector RAG side by side"
- [ ] Query input is visible at the top
- [ ] Two columns are visible side by side (desktop)
- [ ] Both columns have equal width
- [ ] Both columns have equal height (500px)

### ✅ Card Headers
- [ ] Graph RAG shows Network icon + "Graph RAG" title
- [ ] Vector RAG shows Database icon + "Vector RAG" title
- [ ] Headers don't scroll when content scrolls

### ✅ Query Input
- [ ] Textarea accepts input
- [ ] Placeholder text is visible
- [ ] "Ask" button is enabled when text is entered
- [ ] "Ask" button is disabled when empty
- [ ] Enter key submits (Shift+Enter adds new line)
- [ ] Button shows loading spinner during query

### ✅ Empty State
- [ ] Before first query, cards show "Ask a question to see results"
- [ ] Empty state is centered in card body

### ✅ Loading State
- [ ] After submitting query, both cards show loading spinner
- [ ] Loading text says "Processing..."
- [ ] Loading state is centered in card body

## Functional Test Checklist

### ✅ Query Submission
1. Type a question: "What is autism?"
2. Click "Ask" button or press Enter
3. Verify:
   - [ ] Query appears in both query pills
   - [ ] Loading spinners appear in both cards
   - [ ] Query input remains on screen (doesn't scroll away)

### ✅ Response Display
1. Wait for responses to load
2. Verify:
   - [ ] Graph RAG response appears in left card
   - [ ] Vector RAG response appears in right card
   - [ ] Both responses are readable
   - [ ] Query pills remain visible at top of each card
   - [ ] Headers remain visible

### ✅ Scroll Behavior (CRITICAL)
1. Submit a query that generates long responses
2. Verify:
   - [ ] **ONLY** the response body scrolls
   - [ ] Card header stays fixed at top
   - [ ] Query pill stays fixed below header
   - [ ] Page doesn't scroll vertically
   - [ ] Horizontal scrolling is prevented
3. Scroll down in left card:
   - [ ] Left card scrolls independently
   - [ ] Right card doesn't scroll
   - [ ] Headers remain fixed
4. Scroll down in right card:
   - [ ] Right card scrolls independently
   - [ ] Left card doesn't scroll
   - [ ] Headers remain fixed

### ✅ Sources Section
1. Verify sources appear below answer text
2. Check each source item:
   - [ ] Filename is displayed
   - [ ] Page number is shown
   - [ ] PDF link works (opens in new tab)
   - [ ] Distance/score is displayed
   - [ ] Source content preview is visible
   - [ ] Hover effect works

### ✅ Error Handling
1. Stop the backend server
2. Submit a query
3. Verify:
   - [ ] Error message appears in card
   - [ ] Error is informative
   - [ ] UI remains stable

## Responsive Design Test

### Desktop (>1024px)
- [ ] Two columns side by side
- [ ] Each column is 50% width
- [ ] Cards are 500px height
- [ ] No horizontal scroll

### Tablet (768px - 1024px)
- [ ] Columns stack vertically
- [ ] Each column is full width
- [ ] Cards are 450px height
- [ ] No horizontal scroll

### Mobile (<768px)
- [ ] Columns stack vertically
- [ ] Full width layout
- [ ] Cards are 450px height
- [ ] Query input is full width
- [ ] Button remains next to input

## Browser Compatibility Test

Test in the following browsers:

- [ ] Chrome (latest)
- [ ] Firefox (latest)
- [ ] Safari (latest)
- [ ] Edge (latest)

## Performance Test

1. Submit 5 consecutive queries
2. Verify:
   - [ ] No memory leaks
   - [ ] Smooth scrolling
   - [ ] No lag in animations
   - [ ] Loading states work consistently

## API Integration Test

### Graph RAG
1. Submit: "What causes autism?"
2. Verify:
   - [ ] Response appears in left card
   - [ ] Sources show graph relationships
   - [ ] Distance scores are displayed
   - [ ] PDF links work

### Vector RAG
1. Submit: "What causes autism?"
2. Verify:
   - [ ] Response appears in right card
   - [ ] Sources show document chunks
   - [ ] Distance scores are displayed
   - [ ] PDF links work

### Both RAG Systems
1. Submit: "How many people have autism?"
2. Compare responses:
   - [ ] Graph RAG shows knowledge graph traversal results
   - [ ] Vector RAG shows semantic search results
   - [ ] Both provide relevant answers
   - [ ] Sources are different (as expected)

## Edge Cases

### Very Long Query
1. Type a 500+ character question
2. Verify:
   - [ ] Query pill shows truncated text with ellipsis
   - [ ] Full query is still submitted to API
   - [ ] No layout breaking

### Very Long Response
1. Submit query that generates 2000+ word response
2. Verify:
   - [ ] Response scrolls smoothly
   - [ ] No performance issues
   - [ ] Headers remain fixed
   - [ ] Card height remains 500px

### Many Sources
1. Submit query that returns 20+ sources
2. Verify:
   - [ ] All sources are displayed
   - [ ] Scrolling works
   - [ ] No layout issues

### No Sources
1. Test with query that returns no sources
2. Verify:
   - [ ] Response displays without sources section
   - [ ] No error occurs
   - [ ] Layout remains stable

## CSS Test

### Visual Inspection
- [ ] Rounded corners on cards (0.75rem)
- [ ] Soft shadows on cards
- [ ] Clean borders (light gray)
- [ ] Proper spacing/padding
- [ ] Font sizes are readable
- [ ] Colors match design (blue primary, gray neutrals)

### Hover States
- [ ] Query submit button has hover effect
- [ ] Source items have hover effect (background lightens)
- [ ] PDF links have hover effect (color change)

### Focus States
- [ ] Query input shows focus ring
- [ ] Button shows focus ring
- [ ] Keyboard navigation works

## Known Issues to Check

If you encounter issues, verify:

1. **Card not scrolling**
   - Check `.rag-card-body` has `overflow-y: auto`
   - Check card has fixed height

2. **Layout breaking on small screens**
   - Check responsive CSS at `@media (max-width: 1024px)`
   - Verify grid switches to 1 column

3. **Query pill not showing**
   - Ensure query state is set after submission
   - Check conditional rendering in `renderRAGCard`

4. **Sources not linking to PDFs**
   - Verify backend server is running
   - Check PDF file paths in backend

## Development Commands

```bash
# Run development server
npm run dev

# Build for production
npm run build

# Start production server
npm run start

# Run linter
npm run lint
```

## Rollback Instructions

If you need to revert to the previous layout:

1. The original files have been replaced
2. Use git to restore previous versions:
   ```bash
   cd frontend
   git checkout HEAD~1 app/page.tsx
   git checkout HEAD~1 app/globals.css
   ```

## Success Criteria

The redesign is successful if:

✅ All layout tests pass
✅ All functional tests pass
✅ All responsive tests pass
✅ Both RAG systems work correctly
✅ Scrolling behavior is correct (only body scrolls)
✅ No backend functionality is broken
✅ Performance is acceptable

## Support

If you encounter issues:

1. Check browser console for errors
2. Verify backend is running (`http://localhost:8000/health`)
3. Check Neo4j is running (for Graph RAG)
4. Review `LAYOUT_REDESIGN.md` for architecture details
5. Review `LAYOUT_STRUCTURE.md` for visual reference
