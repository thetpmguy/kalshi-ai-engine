const API_BASE_URL = 'http://localhost:8000';

// DOM Elements
const questionInput = document.getElementById('question-input');
const askButton = document.getElementById('ask-button');
const buttonText = document.getElementById('button-text');
const buttonSpinner = document.getElementById('button-spinner');
const resultsSection = document.getElementById('results-section');
const errorSection = document.getElementById('error-section');
const errorMessage = document.getElementById('error-message');

// Event Listeners
askButton.addEventListener('click', handleAskQuestion);
questionInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && e.ctrlKey) {
        handleAskQuestion();
    }
});

// Ask Question Handler
async function handleAskQuestion() {
    const question = questionInput.value.trim();
    
    if (!question) {
        showError('Please enter a question');
        return;
    }

    // Show loading state
    setLoading(true);
    hideError();
    hideResults();

    try {
        const response = await fetch(`${API_BASE_URL}/ask`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ text: question })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to get response');
        }

        const data = await response.json();
        displayResults(data);

    } catch (error) {
        console.error('Error:', error);
        showError(error.message || 'An error occurred. Please try again.');
    } finally {
        setLoading(false);
    }
}

// Display Results
function displayResults(data) {
    // Question
    document.getElementById('result-question').textContent = data.question;

    // Probability - handle 0% as "No Data"
    const probability = data.probability;
    const probabilityPercent = Math.round(probability * 100);
    
    if (probability === 0 || probability === null || probability === undefined) {
        document.getElementById('probability-value').textContent = 'No Data';
        document.getElementById('probability-value').style.fontSize = '2rem';
    } else {
        document.getElementById('probability-value').textContent = `${probabilityPercent}%`;
        document.getElementById('probability-value').style.fontSize = '4rem';
    }

    // Confidence
    const confidenceBadge = document.getElementById('confidence-badge');
    const confidenceText = document.getElementById('confidence-text');
    confidenceBadge.className = `confidence-badge ${data.confidence}`;
    confidenceText.textContent = data.confidence.charAt(0).toUpperCase() + data.confidence.slice(1);

    // Explanation
    document.getElementById('explanation-text').textContent = data.explanation;

    // Key Drivers
    const driversList = document.getElementById('drivers-list');
    if (data.key_drivers && data.key_drivers.length > 0) {
        driversList.innerHTML = data.key_drivers.map(driver => `
            <div class="driver-item">
                <h4>${driver.factor}</h4>
                <span class="impact ${driver.impact}">${driver.impact}</span>
                <p>${driver.explanation}</p>
            </div>
        `).join('');
        document.getElementById('drivers-section').style.display = 'block';
    } else {
        document.getElementById('drivers-section').style.display = 'none';
    }

    // Alternative Outcomes
    const alternativesList = document.getElementById('alternatives-list');
    if (data.alternative_outcomes && data.alternative_outcomes.length > 0) {
        alternativesList.innerHTML = data.alternative_outcomes.map(alt => `
            <div class="alternative-item">
                <h4>${alt.scenario}</h4>
                <span class="alternative-probability">${Math.round(alt.probability * 100)}%</span>
                ${alt.conditions && alt.conditions.length > 0 ? `
                    <ul>
                        ${alt.conditions.map(condition => `<li>${condition}</li>`).join('')}
                    </ul>
                ` : ''}
            </div>
        `).join('');
        document.getElementById('alternatives-section').style.display = 'block';
    } else {
        document.getElementById('alternatives-section').style.display = 'none';
    }

    // What Would Change
    const whatWouldChangeList = document.getElementById('what-would-change-list');
    if (data.what_would_change && data.what_would_change.length > 0) {
        whatWouldChangeList.innerHTML = data.what_would_change.map(item => 
            `<li>${item}</li>`
        ).join('');
        document.getElementById('what-would-change-section').style.display = 'block';
    } else {
        document.getElementById('what-would-change-section').style.display = 'none';
    }

    // Market Evidence
    document.getElementById('market-evidence-text').textContent = data.market_evidence;

    // Kalshi Market Link
    const kalshiLinkSection = document.getElementById('kalshi-link-section');
    const kalshiLink = document.getElementById('kalshi-market-link');
    if (data.kalshi_market_url) {
        kalshiLink.href = data.kalshi_market_url;
        kalshiLinkSection.style.display = 'block';
    } else {
        kalshiLinkSection.style.display = 'none';
    }

    // Show YES/NO probabilities if available
    if (data.yes_probability !== undefined && data.no_probability !== undefined) {
        const yesPercent = Math.round(data.yes_probability * 100);
        const noPercent = Math.round(data.no_probability * 100);
        // Could add a visual indicator for YES/NO probabilities
        console.log(`YES: ${yesPercent}%, NO: ${noPercent}%`);
    }

    // Show results
    resultsSection.style.display = 'block';
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// Utility Functions
function setLoading(loading) {
    askButton.disabled = loading;
    buttonText.style.display = loading ? 'none' : 'inline';
    buttonSpinner.style.display = loading ? 'inline' : 'none';
}

function showError(message) {
    errorMessage.textContent = message;
    errorSection.style.display = 'block';
    errorSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function hideError() {
    errorSection.style.display = 'none';
}

function hideResults() {
    resultsSection.style.display = 'none';
}

