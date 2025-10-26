# LeetCode Problem Picker

A web application that helps you randomly select LeetCode problems based on multiple topics and difficulty levels for blind practice.

## Features

- **Multiple Topic Selection**: Choose from 20+ algorithm topics (two-pointers, dynamic programming, graphs, etc.)
- **Multiple Difficulty Selection**: Select Easy, Medium, Hard, or any combination
- **Percentage-Based Filtering**: Set custom percentages for topics and difficulties (e.g., 30% backtracking, 70% array)
- **Optional Difficulty Percentages**: Use a checkbox to enable/disable difficulty percentage filtering - unchecked gets all problems from selected difficulties
- **Two-Step Selection Process**: 
  1. Find and display all matching problems
  2. Click "Select Randomly" to pick one problem
- **Random Problem Selection**: Get random problems for blind practice
- **Caching**: Reduces API calls with local caching
- **Modern UI**: Clean, responsive web interface
- **Tag Reveal Option**: Optionally show problem tags after selection

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Run the Flask application:
```bash
python app.py
```

3. Open your browser and go to `http://localhost:5000`

## Usage

### Web Interface
1. Select one or more topics from the dropdown
2. Select one or more difficulty levels
3. If you selected multiple topics, set percentage distributions (must total 100%)
4. If you selected multiple difficulties, check the "Use difficulty percentages" box to filter by percentages, or leave unchecked to get all problems
5. Optionally include paid problems and reveal tags
6. Click "Find Problems" to see all matching problems
7. Click "Select Randomly" to pick one problem from the list
8. Use "Select Another" to get a different random problem, or "Back to All Problems" to see the full list again

### Command Line (Original)
You can still use the original command-line interface:

```bash
python problem.py --topics two-pointers,sliding-window,greedy --difficulties MEDIUM,HARD --count 3
```

## Available Topics

- Array
- Binary Search
- Backtracking
- Bit Manipulation
- Dynamic Programming
- Graph
- Greedy
- Hash Table
- Heap
- Intervals
- Linked List
- Math
- Matrix
- Monotonic Stack
- Prefix Sum
- Queue
- Sliding Window
- Stack
- String
- Tree
- Trie
- Two Pointers
- Union Find

## API Endpoints

- `GET /` - Main web interface
- `GET /api/topics` - Get available topics
- `POST /api/problems` - Get random problems based on criteria

## Example API Request

```json
{
  "topics": ["two-pointers", "dynamic-programming"],
  "difficulties": ["MEDIUM", "HARD"],
  "topic_percentages": {
    "two-pointers": 30,
    "dynamic-programming": 70
  },
  "difficulty_percentages": {
    "MEDIUM": 60,
    "HARD": 40
  },
  "include_paid": false,
  "reveal_tags": true
}
```
