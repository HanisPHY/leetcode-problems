// Global state
let selectedTopics = [];
let selectedDifficulties = [];
let availableTopics = [];
let allProblems = [];
let currentSelectedProblem = null;

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    loadTopics();
    setupEventListeners();
});

// Load available topics from the API
async function loadTopics() {
    try {
        const response = await fetch('/api/topics');
        const topics = await response.json();
        availableTopics = topics;
        populateTopicsDropdown(topics);
    } catch (error) {
        console.error('Error loading topics:', error);
        showError('Failed to load topics. Please refresh the page.');
    }
}

// Populate the topics dropdown
function populateTopicsDropdown(topics) {
    const topicsOptions = document.getElementById('topicsOptions');
    topicsOptions.innerHTML = '';
    
    topics.forEach(topic => {
        const option = document.createElement('div');
        option.className = 'option';
        option.setAttribute('data-value', topic.value);
        option.innerHTML = `<span>${topic.label}</span>`;
        option.onclick = () => selectOption('topics', topic.value, topic.label);
        topicsOptions.appendChild(option);
    });
}

// Setup event listeners
function setupEventListeners() {
    // Form submission
    document.getElementById('problemForm').addEventListener('submit', handleFormSubmit);
    
    // Close dropdowns when clicking outside
    document.addEventListener('click', function(e) {
        if (!e.target.closest('.multi-select')) {
            closeAllDropdowns();
        }
    });
}

// Toggle dropdown
function toggleDropdown(type) {
    const dropdown = document.getElementById(`${type}Select`);
    const isOpen = dropdown.classList.contains('open');
    
    // Close all dropdowns first
    closeAllDropdowns();
    
    // Open this dropdown if it wasn't open
    if (!isOpen) {
        dropdown.classList.add('open');
    }
}

// Close all dropdowns
function closeAllDropdowns() {
    document.querySelectorAll('.multi-select').forEach(dropdown => {
        dropdown.classList.remove('open');
    });
}

// Select an option
function selectOption(type, value, label) {
    if (type === 'topics') {
        if (!selectedTopics.find(t => t.value === value)) {
            selectedTopics.push({ value, label });
            updateSelectedItems('topics');
        }
    } else if (type === 'difficulties') {
        if (!selectedDifficulties.find(d => d.value === value)) {
            selectedDifficulties.push({ value, label });
            updateSelectedItems('difficulties');
        }
    }
    
    closeAllDropdowns();
}

// Remove selected item
function removeSelectedItem(type, value) {
    if (type === 'topics') {
        selectedTopics = selectedTopics.filter(t => t.value !== value);
        updateSelectedItems('topics');
    } else if (type === 'difficulties') {
        selectedDifficulties = selectedDifficulties.filter(d => d.value !== value);
        updateSelectedItems('difficulties');
    }
}

// Update selected items display
function updateSelectedItems(type) {
    const container = document.getElementById(`selected${type.charAt(0).toUpperCase() + type.slice(1)}`);
    const items = type === 'topics' ? selectedTopics : selectedDifficulties;
    
    if (!container) {
        console.error(`Could not find container for ${type}`);
        return;
    }
    
    container.innerHTML = '';
    
    items.forEach(item => {
        const selectedItem = document.createElement('div');
        selectedItem.className = 'selected-item';
        
        if (type === 'difficulties') {
            selectedItem.innerHTML = `
                <span class="difficulty ${item.value.toLowerCase()}">${item.label}</span>
                <span class="remove" onclick="removeSelectedItem('${type}', '${item.value}')">&times;</span>
            `;
        } else {
            selectedItem.innerHTML = `
                <span>${item.label}</span>
                <span class="remove" onclick="removeSelectedItem('${type}', '${item.value}')">&times;</span>
            `;
        }
        
        container.appendChild(selectedItem);
    });
    
    // Update select header text
    const selectText = document.querySelector(`#${type}Select .select-text`);
    if (items.length === 0) {
        selectText.textContent = `Select ${type}...`;
    } else {
        selectText.textContent = `${items.length} selected`;
    }
    
    // Show/hide percentage inputs
    updatePercentageInputs(type);
}

// Toggle difficulty percentages based on checkbox
function toggleDifficultyPercentages() {
    const checkbox = document.getElementById('useDifficultyPercentages');
    const percentageContainer = document.getElementById('difficultyPercentageContainer');
    
    if (checkbox.checked) {
        percentageContainer.style.display = 'block';
        // Create percentage inputs if they don't exist
        if (percentageContainer.children.length === 0) {
            createDifficultyPercentageInputs();
        }
    } else {
        percentageContainer.style.display = 'none';
    }
}

// Create difficulty percentage inputs
function createDifficultyPercentageInputs() {
    const percentageContainer = document.getElementById('difficultyPercentageContainer');
    percentageContainer.innerHTML = '';
    
    selectedDifficulties.forEach(item => {
        const percentageItem = document.createElement('div');
        percentageItem.className = 'percentage-item';
        
        const label = document.createElement('label');
        label.textContent = item.label;
        
        const input = document.createElement('input');
        input.type = 'number';
        input.min = '0';
        input.max = '100';
        input.value = Math.round(100 / selectedDifficulties.length);
        input.onchange = () => updatePercentageTotal('difficulties');
        
        percentageItem.appendChild(label);
        percentageItem.appendChild(input);
        percentageContainer.appendChild(percentageItem);
    });
    
    // Add total display
    const totalDiv = document.createElement('div');
    totalDiv.className = 'percentage-total';
    totalDiv.id = 'difficultyPercentageTotal';
    percentageContainer.appendChild(totalDiv);
    
    updatePercentageTotal('difficulties');
}

// Update percentage inputs
function updatePercentageInputs(type) {
    const items = type === 'topics' ? selectedTopics : selectedDifficulties;
    // Fix the naming to match HTML: topic/difficulty (not topics/difficulties)
    const typeName = type === 'topics' ? 'topic' : 'difficulty';
    const percentageContainer = document.getElementById(`${typeName}PercentageContainer`);
    const percentageSection = document.getElementById(`${typeName}Percentages`);
    
    
    if (!percentageContainer || !percentageSection) {
        console.error(`Could not find percentage elements for ${type}`);
        console.error(`Looking for: ${typeName}PercentageContainer and ${typeName}Percentages`);
        return;
    }
    
    if (items.length <= 1) {
        percentageSection.style.display = 'none';
        return;
    }
    
    percentageSection.style.display = 'block';
    
    if (type === 'topics') {
        // For topics, always show percentage inputs
        percentageContainer.innerHTML = '';
        
        items.forEach(item => {
            const percentageItem = document.createElement('div');
            percentageItem.className = 'percentage-item';
            
            const label = document.createElement('label');
            label.textContent = item.label;
            
            const input = document.createElement('input');
            input.type = 'number';
            input.min = '0';
            input.max = '100';
            input.value = Math.round(100 / items.length);
            input.onchange = () => updatePercentageTotal(type);
            
            percentageItem.appendChild(label);
            percentageItem.appendChild(input);
            percentageContainer.appendChild(percentageItem);
        });
        
        // Add total display
        const totalDiv = document.createElement('div');
        totalDiv.className = 'percentage-total';
        totalDiv.id = `${typeName}PercentageTotal`;
        percentageContainer.appendChild(totalDiv);
        
        updatePercentageTotal(type);
    } else {
        // For difficulties, just show the section with checkbox
        // The percentage inputs will be created when checkbox is checked
        const checkbox = document.getElementById('useDifficultyPercentages');
        if (checkbox && checkbox.checked) {
            createDifficultyPercentageInputs();
        }
    }
}

// Update percentage total
function updatePercentageTotal(type) {
    const items = type === 'topics' ? selectedTopics : selectedDifficulties;
    // Fix the naming to match HTML: topic/difficulty (not topics/difficulties)
    const typeName = type === 'topics' ? 'topic' : 'difficulty';
    const totalDiv = document.getElementById(`${typeName}PercentageTotal`);
    
    let total = 0;
    items.forEach((item, index) => {
        const input = document.querySelector(`#${typeName}PercentageContainer .percentage-item:nth-child(${index + 1}) input`);
        total += parseInt(input.value) || 0;
    });
    
    if (type === 'difficulties') {
        // For difficulties, show different messages based on checkbox state
        const checkbox = document.getElementById('useDifficultyPercentages');
        if (checkbox && checkbox.checked) {
            if (total === 100) {
                totalDiv.textContent = `Total: ${total}% (Will filter by percentages)`;
                totalDiv.className = 'percentage-total valid';
            } else {
                totalDiv.textContent = `Total: ${total}% (Must total 100% to filter)`;
                totalDiv.className = 'percentage-total invalid';
            }
        } else {
            totalDiv.textContent = `Total: ${total}% (Will get all problems from selected difficulties)`;
            totalDiv.className = 'percentage-total optional';
        }
    } else {
        // For topics, require 100%
        totalDiv.textContent = `Total: ${total}%`;
        if (total === 100) {
            totalDiv.className = 'percentage-total valid';
        } else {
            totalDiv.className = 'percentage-total invalid';
        }
    }
}

// Get percentage values
function getPercentageValues(type) {
    const items = type === 'topics' ? selectedTopics : selectedDifficulties;
    const percentages = {};
    // Fix the naming to match HTML: topic/difficulty (not topics/difficulties)
    const typeName = type === 'topics' ? 'topic' : 'difficulty';
    
    items.forEach((item, index) => {
        const input = document.querySelector(`#${typeName}PercentageContainer .percentage-item:nth-child(${index + 1}) input`);
        if (input) {
            percentages[item.value] = parseInt(input.value) || 0;
        } else {
            // If no percentage input exists, distribute evenly
            percentages[item.value] = Math.round(100 / items.length);
        }
    });
    
    return percentages;
}

// Handle form submission
async function handleFormSubmit(e) {
    e.preventDefault();
    
    
    // Validate selections
    if (selectedTopics.length === 0) {
        showError('Please select at least one topic.');
        return;
    }
    
    if (selectedDifficulties.length === 0) {
        showError('Please select at least one difficulty.');
        return;
    }
    
    // Validate percentages if multiple items selected
    if (selectedTopics.length > 1) {
        const topicPercentages = getPercentageValues('topics');
        const topicTotal = Object.values(topicPercentages).reduce((a, b) => a + b, 0);
        if (topicTotal !== 100) {
            showError('Topic percentages must total 100%.');
            return;
        }
    }
    
    // Difficulty percentages are optional - if not set to 100%, we'll just get all problems
    // No validation needed for difficulties
    
    // Get form data
    const includePaid = document.getElementById('includePaid').checked;
    const revealTags = document.getElementById('revealTags').checked;
    
    
    // Show loading
    showLoading(true);
    hideError();
    hideResults();
    
    try {
        // Prepare request data
        const requestData = {
            topics: selectedTopics.map(t => t.value),
            difficulties: selectedDifficulties.map(d => d.value),
            topic_percentages: selectedTopics.length > 1 ? getPercentageValues('topics') : null,
            include_paid: includePaid,
            reveal_tags: revealTags
        };
        
        // Only include difficulty percentages if checkbox is checked and percentages total 100%
        if (selectedDifficulties.length > 1) {
            const checkbox = document.getElementById('useDifficultyPercentages');
            if (checkbox && checkbox.checked) {
                const difficultyPercentages = getPercentageValues('difficulties');
                const difficultyTotal = Object.values(difficultyPercentages).reduce((a, b) => a + b, 0);
                if (difficultyTotal === 100) {
                    requestData.difficulty_percentages = difficultyPercentages;
                } else {
                    showError('Difficulty percentages must total 100% when using percentage filtering.');
                    showLoading(false);
                    return;
                }
            }
        }
        
        
        // Make API request
        const response = await fetch('/api/problems', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestData)
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'Failed to fetch problems');
        }
        
        // Store all problems and display results
        allProblems = data.problems;
        displayAllProblems(data);
        
    } catch (error) {
        console.error('Error fetching problems:', error);
        showError(error.message || 'Failed to fetch problems. Please try again.');
    } finally {
        showLoading(false);
    }
}

// Display all problems
function displayAllProblems(data) {
    
    const resultsContainer = document.getElementById('resultsContainer');
    const resultsInfo = document.getElementById('resultsInfo');
    const problemsList = document.getElementById('problemsList');
    
    if (!resultsContainer || !resultsInfo || !problemsList) {
        console.error('Could not find result elements');
        return;
    }
    
    // Update results info
    const topicsText = data.selected_topics.join(', ');
    const difficultiesText = data.selected_difficulties.join(', ');
    resultsInfo.innerHTML = `
        Found ${data.total_matched} problems matching your criteria.<br>
        <strong>Topics:</strong> ${topicsText} | <strong>Difficulties:</strong> ${difficultiesText}
    `;
    
    // Display problems
    problemsList.innerHTML = '';
    
    
    data.problems.forEach(problem => {
        const problemCard = document.createElement('div');
        problemCard.className = 'problem-card';
        problemCard.setAttribute('data-problem-id', problem.id);
        
        let tagsHtml = '';
        if (problem.tags && problem.tags.length > 0) {
            tagsHtml = `
                <div class="problem-tags">
                    ${problem.tags.map(tag => `<span class="tag">${tag.name}</span>`).join('')}
                </div>
            `;
        }
        
        problemCard.innerHTML = `
            <div class="problem-header">
                <a href="${problem.url}" target="_blank" class="problem-title">
                    ${problem.title}
                </a>
                <span class="problem-id">#${problem.id}</span>
            </div>
            <div class="problem-meta">
                <span class="difficulty ${problem.difficulty.toLowerCase()}">${problem.difficulty}</span>
                <span class="acceptance-rate">Acceptance: ${(problem.acceptance_rate * 100).toFixed(1)}%</span>
            </div>
            ${tagsHtml}
        `;
        
        problemsList.appendChild(problemCard);
    });
    
    // Show results
    resultsContainer.style.display = 'block';
    resultsContainer.scrollIntoView({ behavior: 'smooth' });
    
}

// Select random problem
function selectRandomProblem() {
    if (allProblems.length === 0) {
        showError('No problems available to select from.');
        return;
    }
    
    const randomIndex = Math.floor(Math.random() * allProblems.length);
    currentSelectedProblem = allProblems[randomIndex];
    
    displaySelectedProblem(currentSelectedProblem);
}

// Display selected problem
function displaySelectedProblem(problem) {
    const selectedContainer = document.getElementById('selectedProblemContainer');
    const selectedProblem = document.getElementById('selectedProblem');
    
    let tagsHtml = '';
    if (problem.tags && problem.tags.length > 0) {
        tagsHtml = `
            <div class="problem-tags">
                ${problem.tags.map(tag => `<span class="tag">${tag.name}</span>`).join('')}
            </div>
        `;
    }
    
    selectedProblem.innerHTML = `
        <div class="problem-card selected">
            <div class="problem-header">
                <a href="${problem.url}" target="_blank" class="problem-title">
                    ${problem.title}
                </a>
                <span class="problem-id">#${problem.id}</span>
            </div>
            <div class="problem-meta">
                <span class="difficulty ${problem.difficulty.toLowerCase()}">${problem.difficulty}</span>
                <span class="acceptance-rate">Acceptance: ${(problem.acceptance_rate * 100).toFixed(1)}%</span>
            </div>
            ${tagsHtml}
        </div>
    `;
    
    // Hide all problems list and show selected problem
    document.getElementById('resultsContainer').style.display = 'none';
    selectedContainer.style.display = 'block';
    selectedContainer.scrollIntoView({ behavior: 'smooth' });
}

// Select new random problem
function selectNewRandomProblem() {
    selectRandomProblem();
}

// Show all problems again
function showAllProblems() {
    document.getElementById('selectedProblemContainer').style.display = 'none';
    document.getElementById('resultsContainer').style.display = 'block';
}

// Show/hide loading
function showLoading(show) {
    const loading = document.getElementById('loading');
    const submitBtn = document.getElementById('submitBtn');
    
    if (show) {
        loading.style.display = 'block';
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Picking Problems...';
    } else {
        loading.style.display = 'none';
        submitBtn.disabled = false;
        submitBtn.innerHTML = '<i class="fas fa-dice"></i> Pick Problems';
    }
}

// Show error message
function showError(message) {
    const error = document.getElementById('error');
    const errorMessage = document.getElementById('errorMessage');
    
    errorMessage.textContent = message;
    error.style.display = 'flex';
    error.scrollIntoView({ behavior: 'smooth' });
}

// Hide error message
function hideError() {
    const error = document.getElementById('error');
    error.style.display = 'none';
}

// Hide results
function hideResults() {
    const resultsContainer = document.getElementById('resultsContainer');
    resultsContainer.style.display = 'none';
}
