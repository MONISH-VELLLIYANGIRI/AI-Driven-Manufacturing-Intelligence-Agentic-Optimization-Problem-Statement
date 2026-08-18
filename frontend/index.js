// State Management
let state = {
    activeTab: 'dashboard',
    batches: [],
    selectedBatchId: 'T001',
    selectedBatchData: null,
    currentChartType: 'vibration',
    regulatoryCarbonThreshold: 26.0,
    goldenSignature: null,
    lastOptimizationResult: null,
    featureImportances: null,
    copilotOpen: false,
    isMuted: false,
    isRecording: false,
    mediaRecorder: null,
    audioChunks: [],
    audioPlayer: null
};

// Charts Cache
let charts = {
    timeSeries: null,
    explanation: null,
    carbon: null
};

// Initialize App
window.addEventListener('DOMContentLoaded', () => {
    initApp();
});

async function initApp() {
    showToast("Connecting to Aegis Manufacturing Server...");
    try {
        await loadBatchesList();
        await loadGoldenSignature();
        switchTab('dashboard');
    } catch (e) {
        showToast("Error during system load. Check server connection.");
        console.error(e);
    }
}

// REST Requests Helper
async function apiCall(endpoint, method = 'GET', body = null) {
    const options = {
        method,
        headers: {
            'Content-Type': 'application/json'
        }
    };
    if (body) {
        options.body = JSON.stringify(body);
    }
    const response = await fetch(endpoint, options);
    if (!response.ok) {
        const err = await response.json();
        throw new Error(err.detail || "API request failed");
    }
    return response.json();
}

// Toast Notifications
function showToast(message) {
    const toast = document.getElementById('toast');
    const msgEl = document.getElementById('toast-message');
    msgEl.innerText = message;
    toast.classList.add('show');
    
    // Auto-hide after 3.5 seconds
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3500);
}

// Switch Tabs
function switchTab(tabId) {
    state.activeTab = tabId;
    
    // Update navigation styles
    document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
    document.getElementById(`tab-${tabId}`).classList.add('active');
    
    // Toggle view sections
    document.querySelectorAll('.view-section').forEach(el => el.classList.remove('active'));
    document.getElementById(`view-${tabId}`).classList.add('active');
    
    // Update titles
    const titleEl = document.getElementById('page-title');
    const subtitleEl = document.getElementById('page-subtitle');
    
    if (tabId === 'dashboard') {
        titleEl.innerText = "Operational Dashboard";
        subtitleEl.innerText = "Real-time batch performance, energy pattern intelligence, and multi-objective optimization.";
        renderDashboard();
    } else if (tabId === 'batch-explorer') {
        titleEl.innerText = "Batch Detail Explorer";
        subtitleEl.innerText = "Detailed visual breakdown of batch process phases, time-series profiles, and reliability diagnostics.";
        setupBatchExplorer();
    } else if (tabId === 'simulator') {
        titleEl.innerText = "Multi-Target Predictive Simulator";
        subtitleEl.innerText = "Simulate how changing controllable recipe settings affects quality targets and energy scores.";
        runSimulation();
    } else if (tabId === 'optimizer') {
        titleEl.innerText = "Optimization & Recommendations Engine";
        subtitleEl.innerText = "Find the Pareto-optimal parameter set for custom quality, yield, and energy goals.";
        setupOptimizer();
    } else if (tabId === 'carbon') {
        titleEl.innerText = "Carbon Management & Compliance";
        subtitleEl.innerText = "Integrate regulatory limits into dynamic target setting and measure cumulative green metrics.";
        renderCarbonTab();
    }
}

// Load batches list on start
async function loadBatchesList() {
    state.batches = await apiCall('/api/batches');
    
    // Populate dropdown selector in explorer
    const selector = document.getElementById('batch-detail-selector');
    selector.innerHTML = '';
    state.batches.forEach(b => {
        const opt = document.createElement('option');
        opt.value = b.Batch_ID;
        opt.innerText = `Batch ${b.Batch_ID} (${b.Status})`;
        selector.appendChild(opt);
    });
}

// Load Golden Signature
async function loadGoldenSignature() {
    state.goldenSignature = await apiCall('/api/golden-signature');
    updateGoldenSignatureQuickPanel();
}

function updateGoldenSignatureQuickPanel() {
    if (!state.goldenSignature) return;
    
    document.getElementById('quick-gs-yield').innerText = `${state.goldenSignature.Yield_Score.toFixed(1)}%`;
    document.getElementById('quick-gs-energy').innerText = `${state.goldenSignature.Avg_Power_Consumption.toFixed(2)} kW`;
    document.getElementById('quick-gs-quality').innerText = `${state.goldenSignature.Quality_Score.toFixed(1)}%`;
}

// TAB 1: DASHBOARD VIEW
async function renderDashboard() {
    // 1. Calculate overall stats
    const total = state.batches.length;
    const oos = state.batches.filter(b => b.Status === 'Out-of-Spec').length;
    
    let sumEnergy = 0;
    state.batches.forEach(b => sumEnergy += b.Avg_Power_Consumption);
    const avgEnergy = sumEnergy / total;
    
    // Carbon footprint (0.5 kg CO2e / kWh)
    const avgCarbon = avgEnergy * 0.5;

    document.getElementById('stat-total-batches').innerText = total;
    document.getElementById('stat-oos-batches').innerText = oos;
    document.getElementById('stat-avg-energy').innerText = `${avgEnergy.toFixed(2)} kW`;
    document.getElementById('stat-avg-carbon').innerText = `${avgCarbon.toFixed(1)} kg CO₂e`;

    // 2. Render Batches Table
    renderBatchesTable(state.batches);

    // 3. Render Global Anomalies list
    renderGlobalAnomalies();
}

function renderBatchesTable(batchList) {
    const tbody = document.getElementById('batches-table-body');
    tbody.innerHTML = '';
    
    if (batchList.length === 0) {
        tbody.innerHTML = `<tr><td colspan="8" class="text-center">No batches found matching criteria.</td></tr>`;
        return;
    }

    batchList.forEach(b => {
        const tr = document.createElement('tr');
        const statusClass = b.Status.toLowerCase().replace(' ', '-');
        
        tr.innerHTML = `
            <td><strong>${b.Batch_ID}</strong></td>
            <td><span class="status-badge ${statusClass}">${b.Status}</span></td>
            <td>${b.Hardness.toFixed(1)}</td>
            <td>${b.Friability.toFixed(2)}%</td>
            <td>${b.Disintegration_Time.toFixed(1)}</td>
            <td>${b.Dissolution_Rate.toFixed(1)}%</td>
            <td>${b.Avg_Power_Consumption.toFixed(2)}</td>
            <td>
                <button class="btn btn-outline animate-btn" onclick="viewBatchInExplorer('${b.Batch_ID}')">Inspect</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

function filterBatchesTable() {
    const query = document.getElementById('batch-search').value.toUpperCase();
    const filter = document.getElementById('batch-filter-status').value;
    
    const filtered = state.batches.filter(b => {
        const matchesSearch = b.Batch_ID.includes(query);
        const matchesFilter = (filter === 'ALL') || (b.Status === filter);
        return matchesSearch && matchesFilter;
    });
    
    renderBatchesTable(filtered);
}

function viewBatchInExplorer(batchId) {
    state.selectedBatchId = batchId;
    document.getElementById('batch-detail-selector').value = batchId;
    switchTab('batch-explorer');
}

async function renderGlobalAnomalies() {
    const container = document.getElementById('anomalies-list-container');
    container.innerHTML = '<p class="text-muted">Scanning time-series data...</p>';
    
    try {
        const response = await apiCall('/api/anomalies');
        container.innerHTML = '';
        
        const badge = document.getElementById('anomalies-badge');
        badge.innerText = response.total_anomalies_count;
        
        if (response.total_anomalies_count === 0) {
            container.innerHTML = '<div class="empty-state"><p>All equipment and processes performing optimally. No alarms active.</p></div>';
            return;
        }

        const list = response.anomalous_batches;
        for (const bid in list) {
            list[bid].forEach(anom => {
                const card = document.createElement('div');
                const severityClass = anom.severity.toLowerCase();
                card.className = `anomaly-alert-card severity-${severityClass}`;
                
                card.innerHTML = `
                    <div class="anomaly-header-row">
                        <span class="anom-batch">Batch ${bid}</span>
                        <span class="anom-type">${anom.type}</span>
                    </div>
                    <p>${anom.message}</p>
                `;
                card.onclick = () => viewBatchInExplorer(bid);
                container.appendChild(card);
            });
        }
    } catch (e) {
        container.innerHTML = `<p class="text-danger">Failed to scan alarms: ${e.message}</p>`;
    }
}


// TAB 2: BATCH EXPLORER
async function setupBatchExplorer() {
    document.getElementById('batch-detail-selector').value = state.selectedBatchId;
    await loadBatchDetail(state.selectedBatchId);
}

async function loadBatchDetail(batchId) {
    if (!batchId) return;
    
    state.selectedBatchId = batchId;
    document.getElementById('detail-batch-id').innerText = batchId;
    
    // Set status badge in explorer header
    const batchInfo = state.batches.find(b => b.Batch_ID === batchId);
    const statusEl = document.getElementById('detail-batch-status');
    statusEl.innerText = batchInfo ? batchInfo.Status : "--";
    statusEl.className = `status-badge ${batchInfo ? batchInfo.Status.toLowerCase().replace(' ', '-') : ""}`;

    try {
        const detail = await apiCall(`/api/batches/${batchId}`);
        state.selectedBatchData = detail;
        
        renderTimeSeriesChart();
        renderPhaseTimeline();
        renderBatchReliabilityInsights();
    } catch (e) {
        showToast(`Failed to load details for ${batchId}`);
        console.error(e);
    }
}

function renderTimeSeriesChart() {
    if (!state.selectedBatchData || !state.selectedBatchData.time_series) return;
    
    const records = state.selectedBatchData.time_series;
    const timeLabels = records.map(r => r.Time_Minutes);
    
    let datasetLabel = '';
    let datasetData = [];
    let strokeColor = '';
    let fillColor = '';
    
    if (state.currentChartType === 'vibration') {
        datasetLabel = 'Vibration Amplitude (mm/s)';
        datasetData = records.map(r => r.Vibration_mm_s);
        strokeColor = 'hsl(348, 85%, 55%)';
        fillColor = 'rgba(240, 40, 80, 0.05)';
    } else if (state.currentChartType === 'power') {
        datasetLabel = 'Active Power Consumption (kW)';
        datasetData = records.map(r => r.Power_Consumption_kW);
        strokeColor = 'hsl(38, 95%, 55%)';
        fillColor = 'rgba(255, 170, 0, 0.05)';
    } else if (state.currentChartType === 'temp') {
        datasetLabel = 'Temperature (°C)';
        datasetData = records.map(r => r.Temperature_C);
        strokeColor = 'hsl(190, 90%, 50%)';
        fillColor = 'rgba(0, 200, 240, 0.05)';
    } else if (state.currentChartType === 'pressure') {
        datasetLabel = 'Chamber Pressure (Bar)';
        datasetData = records.map(r => r.Pressure_Bar);
        strokeColor = 'hsl(262, 83%, 63%)';
        fillColor = 'rgba(142, 68, 242, 0.05)';
    }

    const ctx = document.getElementById('batch-time-series-chart').getContext('2d');
    
    if (charts.timeSeries) {
        charts.timeSeries.destroy();
    }

    charts.timeSeries = new Chart(ctx, {
        type: 'line',
        data: {
            labels: timeLabels,
            datasets: [{
                label: datasetLabel,
                data: datasetData,
                borderColor: strokeColor,
                backgroundColor: fillColor,
                borderWidth: 2,
                fill: true,
                pointRadius: 0,
                tension: 0.2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: 'rgba(255, 255, 255, 0.7)', font: { family: 'Inter' } }
                }
            },
            scales: {
                x: {
                    title: { display: true, text: 'Time (Minutes)', color: 'rgba(255, 255, 255, 0.6)' },
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: 'rgba(255, 255, 255, 0.5)' }
                },
                y: {
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: 'rgba(255, 255, 255, 0.5)' }
                }
            }
        }
    });
}

function switchChartType(type) {
    state.currentChartType = type;
    document.querySelectorAll('.chart-tab-btn').forEach(btn => btn.classList.remove('active'));
    // Find button based on onclick string
    event.currentTarget.classList.add('active');
    renderTimeSeriesChart();
}

function renderPhaseTimeline() {
    const container = document.getElementById('phase-timeline');
    container.innerHTML = '';
    
    if (!state.selectedBatchData || !state.selectedBatchData.time_series) return;
    
    const records = state.selectedBatchData.time_series;
    
    // Compute duration of each phase in the batch
    const phases = {};
    records.forEach(r => {
        phases[r.Phase] = (phases[r.Phase] || 0) + 1;
    });

    for (const phase in phases) {
        const bar = document.createElement('div');
        const phaseClass = phase.toLowerCase();
        bar.className = `phase-bar ${phaseClass}`;
        
        bar.innerHTML = `
            <span class="phase-name">${phase}</span>
            <span class="phase-dur">${phases[phase]} minutes</span>
        `;
        container.appendChild(bar);
    }
}

function renderBatchReliabilityInsights() {
    const container = document.getElementById('batch-anomalies-container');
    container.innerHTML = '';
    
    if (!state.selectedBatchData) return;
    
    const anomalies = state.selectedBatchData.anomalies;
    if (anomalies.length === 0) {
        container.innerHTML = `
            <div class="empty-state" style="padding: 20px;">
                <span style="font-size: 24px; color: var(--success);">✓</span>
                <p style="margin-top: 8px;">No issues flagged for this batch. Equipment and materials behaved normally.</p>
            </div>
        `;
        return;
    }

    anomalies.forEach(anom => {
        const card = document.createElement('div');
        const severityClass = anom.severity.toLowerCase();
        card.className = `anomaly-alert-card severity-${severityClass}`;
        card.innerHTML = `
            <div class="anomaly-header-row">
                <span class="anom-type">${anom.type} (${anom.phase} Phase)</span>
                <span class="badge ${severityClass === 'high' ? 'alarm' : 'warning'}">${anom.severity}</span>
            </div>
            <p>${anom.message}</p>
        `;
        container.appendChild(card);
    });
}


// TAB 3: PREDICTIVE SIMULATOR
async function runSimulation() {
    // 1. Gather slider values
    const payload = {
        Granulation_Time: parseFloat(document.getElementById('sim-gran-time').value),
        Binder_Amount: parseFloat(document.getElementById('sim-binder').value),
        Drying_Temp: parseFloat(document.getElementById('sim-dry-temp').value),
        Drying_Time: parseFloat(document.getElementById('sim-dry-time').value),
        Compression_Force: parseFloat(document.getElementById('sim-comp-force').value),
        Machine_Speed: parseFloat(document.getElementById('sim-speed').value),
        Lubricant_Conc: parseFloat(document.getElementById('sim-lubricant').value)
    };

    try {
        const response = await apiCall('/api/predict', 'POST', payload);
        
        // 2. Render Radial Gauges (derived scores)
        updateRadialGauge('quality', response.Quality_Score);
        updateRadialGauge('yield', response.Yield_Score);
        updateRadialGauge('performance', response.Performance_Score);
        updateRadialGauge('energy', response.Energy_Score);

        // 3. Render continuous target predictions
        renderContinuousPrediction('hardness', response.Hardness, 80, 110, "N");
        renderContinuousPrediction('friability', response.Friability, 0.1, 1.0, "%", true); // Reverse color (lower is better)
        renderContinuousPrediction('disintegration', response.Disintegration_Time, 3, 15, "min", true);
        renderContinuousPrediction('dissolution', response.Dissolution_Rate, 80, 100, "%");
        renderContinuousPrediction('uniformity', response.Content_Uniformity, 95, 105, "%");
        renderContinuousPrediction('power', response.Avg_Power_Consumption, 20, 27, "kW", true);

        // 4. Load feature contribution (SHAP-like)
        if (!state.featureImportances) {
            state.featureImportances = await apiCall('/api/feature-importances');
        }
        renderFeatureImportancesChart();

    } catch (e) {
        showToast("Simulation failed: " + e.message);
    }
}

function updateSimValue(slider) {
    const units = {
        'sim-gran-time': ' min',
        'sim-binder': ' %',
        'sim-dry-temp': ' °C',
        'sim-dry-time': ' min',
        'sim-comp-force': ' kN',
        'sim-speed': ' RPM',
        'sim-lubricant': ' %'
    };
    document.getElementById(`val-${slider.id}`).innerText = slider.value + units[slider.id];
    
    // Throttled live simulation update
    if (this.simTimeout) clearTimeout(this.simTimeout);
    this.simTimeout = setTimeout(() => {
        runSimulation();
    }, 150);
}

function updateRadialGauge(id, score) {
    const circle = document.getElementById(`score-circle-${id}`);
    const text = document.getElementById(`score-text-${id}`);
    
    // Circular path length is 2 * PI * r = 2 * PI * 40 = 251.2
    const offset = 251.2 - (score / 100.0) * 251.2;
    circle.style.strokeDashoffset = offset;
    text.innerText = `${score.toFixed(1)}%`;
}

function renderContinuousPrediction(id, val, min, max, unit, lowerIsBetter = false) {
    const textEl = document.getElementById(`pred-${id}`);
    const barEl = document.getElementById(`bar-${id}`);
    
    textEl.innerText = `${val.toFixed(2)} ${unit}`;
    
    // Normalize width between min and max
    let pct = ((val - min) / (max - min)) * 100;
    pct = Math.max(0, Math.min(100, pct));
    barEl.style.width = `${pct}%`;
    
    // Color fill based on range limits
    let fill = 'var(--success)';
    if (id === 'hardness') {
        if (val < 80 || val > 110) fill = 'var(--danger)';
    } else if (id === 'friability') {
        if (val > 1.0) fill = 'var(--danger)';
    } else if (id === 'disintegration') {
        if (val > 15) fill = 'var(--danger)';
    } else if (id === 'dissolution') {
        if (val < 85) fill = 'var(--danger)';
    } else if (id === 'uniformity') {
        if (val < 95 || val > 105) fill = 'var(--danger)';
    }
    barEl.style.backgroundColor = fill;
}

function loadFeatureImportances() {
    renderFeatureImportancesChart();
}

function renderFeatureImportancesChart() {
    if (!state.featureImportances) return;
    
    const target = document.getElementById('explanation-target-selector').value;
    
    // Clean display names for features
    const featureDisplayNames = {
        'Granulation_Time': 'Granulation Time',
        'Binder_Amount': 'Binder Amount',
        'Drying_Temp': 'Drying Temperature',
        'Drying_Time': 'Drying Time',
        'Compression_Force': 'Compression Force',
        'Machine_Speed': 'Machine Speed',
        'Lubricant_Conc': 'Lubricant Concentration'
    };
    
    const labels = state.featureImportances.features.map(f => featureDisplayNames[f] || f);
    const datasetData = state.featureImportances.importances[target];
    const algorithm = state.featureImportances.algorithms ? state.featureImportances.algorithms[target] : 'Random Forest';

    const ctx = document.getElementById('explanation-chart-canvas').getContext('2d');
    
    if (charts.explanation) {
        charts.explanation.destroy();
    }

    charts.explanation = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: `Relative Parameter Importance (${algorithm} Weight)`,
                data: datasetData,
                backgroundColor: 'rgba(142, 68, 242, 0.45)',
                borderColor: 'hsl(262, 83%, 63%)',
                borderWidth: 1.5,
                borderRadius: 6
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: {
                    title: { display: true, text: 'Importance Weight', color: 'rgba(255, 255, 255, 0.6)' },
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: 'rgba(255, 255, 255, 0.5)' }
                },
                y: {
                    grid: { display: false },
                    ticks: { color: 'rgba(255, 255, 255, 0.7)', font: { family: 'Outfit' } }
                }
            }
        }
    });
}


// TAB 4: OPTIMIZATION HUB
function setupOptimizer() {
    // Set weights to equal initial distributions
    balanceWeights('initial');
}

function balanceWeights(changed) {
    const sliders = {
        quality: document.getElementById('weight-quality'),
        yield: document.getElementById('weight-yield'),
        performance: document.getElementById('weight-performance'),
        energy: document.getElementById('weight-energy')
    };

    if (changed === 'initial') {
        sliders.quality.value = 25;
        sliders.yield.value = 25;
        sliders.performance.value = 25;
        sliders.energy.value = 25;
    } else {
        const totalSliderVal = parseInt(sliders.quality.value) + 
                               parseInt(sliders.yield.value) + 
                               parseInt(sliders.performance.value) + 
                               parseInt(sliders.energy.value);
        
        // Premium balancing logic: distribute difference among other three sliders
        const diff = 100 - totalSliderVal;
        if (diff !== 0) {
            const others = Object.keys(sliders).filter(k => k !== changed);
            let sumOthers = others.reduce((acc, k) => acc + parseInt(sliders[k].value), 0);
            
            if (sumOthers === 0) {
                // If other sliders are all 0, distribute evenly
                others.forEach(k => sliders[k].value = Math.floor(diff / 3));
            } else {
                // Distribute proportional to their current sizes
                others.forEach(k => {
                    const val = parseInt(sliders[k].value);
                    const adjust = (val / sumOthers) * diff;
                    sliders[k].value = Math.max(0, Math.min(100, Math.round(val + adjust)));
                });
            }
        }
    }

    // Force perfect sum to 100 in case of rounding errors
    let finalSum = parseInt(sliders.quality.value) + 
                   parseInt(sliders.yield.value) + 
                   parseInt(sliders.performance.value) + 
                   parseInt(sliders.energy.value);
    
    if (finalSum !== 100) {
        const diff = 100 - finalSum;
        const keys = Object.keys(sliders);
        // adjust the one that isn't changed
        const adjustKey = keys.find(k => k !== changed) || keys[0];
        sliders[adjustKey].value = Math.max(0, Math.min(100, parseInt(sliders[adjustKey].value) + diff));
    }

    // Update badges
    for (const key in sliders) {
        document.getElementById(`val-weight-${key}`).innerText = `${sliders[key].value}%`;
    }
}

async function calculateOptimization() {
    showToast("Running pareto optimization engine...");
    
    const payload = {
        Quality: parseFloat(document.getElementById('weight-quality').value),
        Yield: parseFloat(document.getElementById('weight-yield').value),
        Performance: parseFloat(document.getElementById('weight-performance').value),
        Energy: parseFloat(document.getElementById('weight-energy').value)
    };

    try {
        const response = await apiCall('/api/optimize', 'POST', payload);
        state.lastOptimizationResult = response;
        
        // Enable promote button
        document.getElementById('promote-signature-btn').removeAttribute('disabled');
        
        renderOptimizationComparison();
        showToast("Optimization finished! Recommended settings loaded.");
    } catch (e) {
        showToast("Optimization failed: " + e.message);
    }
}

function renderOptimizationComparison() {
    if (!state.lastOptimizationResult || !state.goldenSignature) return;
    
    const opt = state.lastOptimizationResult;
    const gs = state.goldenSignature;
    
    const container = document.getElementById('opt-comparison-container');
    container.innerHTML = '';
    
    const grid = document.createElement('div');
    grid.className = 'comparison-grid';
    
    // 1. Parameters Table Card
    const paramsCard = document.createElement('div');
    paramsCard.className = 'comparison-card';
    paramsCard.innerHTML = `<h4>Control Parameters Recipe</h4>`;
    
    const paramNames = {
        'Granulation_Time': ['Granulation Time', 'min'],
        'Binder_Amount': ['Binder Amount', '%'],
        'Drying_Temp': ['Drying Temp', '°C'],
        'Drying_Time': ['Drying Time', 'min'],
        'Compression_Force': ['Compression Force', 'kN'],
        'Machine_Speed': ['Machine Speed', 'RPM'],
        'Lubricant_Conc': ['Lubricant Conc', '%']
    };

    for (const key in paramNames) {
        const row = document.createElement('div');
        row.className = 'comparison-item';
        
        const label = paramNames[key][0];
        const unit = paramNames[key][1];
        const oldVal = gs[key].toFixed(1);
        const newVal = opt.parameters[key].toFixed(1);
        
        // Highlight direction of change
        let diffColor = 'var(--text-main)';
        if (parseFloat(newVal) > parseFloat(oldVal)) diffColor = 'var(--accent)';
        if (parseFloat(newVal) < parseFloat(oldVal)) diffColor = 'hsl(210, 80%, 70%)';

        row.innerHTML = `
            <span>${label}</span>
            <div>
                <span class="comp-val-old">${oldVal}${unit}</span>
                <span style="color: var(--text-muted); margin: 0 6px;">→</span>
                <span class="comp-val-new" style="color: ${diffColor}">${newVal}${unit}</span>
            </div>
        `;
        paramsCard.appendChild(row);
    }

    // 2. Performance Scores Table Card
    const scoresCard = document.createElement('div');
    scoresCard.className = 'comparison-card';
    scoresCard.innerHTML = `<h4>Target Outcomes & Multi-Objective Scores</h4>`;
    
    const outcomeNames = {
        'Quality_Score': ['Composite Quality Score', '%', true],
        'Yield_Score': ['Composite Yield Output', '%', true],
        'Performance_Score': ['Composite Performance Index', '%', true],
        'Avg_Power_Consumption': ['Avg Power Consumption', 'kW', false], // Lower is better
        'Hardness': ['Tablet Hardness', 'N', null],
        'Friability': ['Friability', '%', false]
    };

    for (const key in outcomeNames) {
        const row = document.createElement('div');
        row.className = 'comparison-item';
        
        const label = outcomeNames[key][0];
        const unit = outcomeNames[key][1];
        const direction = outcomeNames[key][2]; // true = higher is better, false = lower is better
        
        const oldVal = gs[key].toFixed(1);
        const newVal = opt.predictions[key].toFixed(1);
        
        let changeText = '';
        let color = 'var(--text-main)';
        
        if (direction === true) {
            if (parseFloat(newVal) > parseFloat(oldVal)) {
                color = 'var(--success)';
                changeText = `(+${(newVal - oldVal).toFixed(1)}%)`;
            }
        } else if (direction === false) {
            if (parseFloat(newVal) < parseFloat(oldVal)) {
                color = 'var(--success)';
                changeText = `(${(newVal - oldVal).toFixed(1)} kW)`;
            }
        }

        row.innerHTML = `
            <span>${label}</span>
            <div>
                <span class="comp-val-old">${oldVal}${unit}</span>
                <span style="color: var(--text-muted); margin: 0 6px;">→</span>
                <span class="comp-val-new" style="color: ${color}">${newVal}${unit} ${changeText}</span>
            </div>
        `;
        scoresCard.appendChild(row);
    }

    grid.appendChild(paramsCard);
    grid.appendChild(scoresCard);
    container.appendChild(grid);
}

async function approveRecommendation() {
    if (!state.lastOptimizationResult) return;
    
    showToast("Promoting recipe to active Golden Signature...");
    const payload = {
        ...state.lastOptimizationResult.parameters,
        ...state.lastOptimizationResult.predictions
    };

    try {
        const res = await apiCall('/api/golden-signature/approve', 'POST', payload);
        showToast(res.message);
        
        // Re-cache golden signature locally
        await loadGoldenSignature();
        renderOptimizationComparison();
    } catch (e) {
        showToast("Failed to promote: " + e.message);
    }
}


// TAB 5: CARBON TAB
function updateCarbonThreshold(val) {
    document.getElementById('val-carbon-threshold').innerText = `${parseFloat(val).toFixed(1)} kg CO₂e / batch`;
    state.regulatoryCarbonThreshold = parseFloat(val);
    
    // Re-render chart with new threshold line
    renderCarbonComplianceChart();
}

function renderCarbonTab() {
    // 1. Calculate savings relative to a baseline of 26.6 kW (maximum recorded baseline average power)
    let totalSavedEnergy = 0;
    let totalSavedCarbon = 0;
    
    const baselinePower = 26.6;
    state.batches.forEach(b => {
        // actual energy saved in kWh = (baseline_power - actual_power) * batch_duration_hours
        const durationHours = b.Duration_Minutes / 60.0;
        const diffPower = baselinePower - b.Avg_Power_Consumption;
        if (diffPower > 0) {
            const savedKWh = diffPower * durationHours;
            totalSavedEnergy += savedKWh;
        }
    });

    totalSavedCarbon = totalSavedEnergy * 0.5; // Grid carbon factor

    document.getElementById('total-saved-energy').innerText = `${totalSavedEnergy.toFixed(0)} kWh`;
    document.getElementById('total-saved-carbon').innerText = `${totalSavedCarbon.toFixed(1)} kg`;

    // 2. Render Compliance Chart
    renderCarbonComplianceChart();
}

function renderCarbonComplianceChart() {
    const ctx = document.getElementById('carbon-compliance-chart').getContext('2d');
    
    const labels = state.batches.map(b => b.Batch_ID);
    // convert kW to kg CO2e: (Avg_Power * (Duration_Min / 60)) * 0.5 grid factor
    const emissions = state.batches.map(b => (b.Avg_Power_Consumption * (b.Duration_Minutes / 60.0)) * 0.5);
    
    // Bar color based on compliance
    const backgroundColors = emissions.map(e => e <= state.regulatoryCarbonThreshold ? 'rgba(10, 200, 120, 0.45)' : 'rgba(240, 40, 80, 0.45)');
    const borderColors = emissions.map(e => e <= state.regulatoryCarbonThreshold ? 'var(--success)' : 'var(--danger)');

    if (charts.carbon) {
        charts.carbon.destroy();
    }

    charts.carbon = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Batch Carbon Emissions (kg CO₂e)',
                    data: emissions,
                    backgroundColor: backgroundColors,
                    borderColor: borderColors,
                    borderWidth: 1.5,
                    borderRadius: 4
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: 'rgba(255, 255, 255, 0.7)', font: { family: 'Inter' } }
                },
                // Custom plugin/annotation to draw threshold line
                tooltip: {
                    callbacks: {
                        afterBody: function(items) {
                            const val = items[0].raw;
                            const diff = val - state.regulatoryCarbonThreshold;
                            if (diff > 0) {
                                return `Overshoot: +${diff.toFixed(2)} kg CO₂e`;
                            } else {
                                return `Compliance margin: ${Math.abs(diff).toFixed(2)} kg CO₂e`;
                            }
                        }
                    }
                }
            },
            scales: {
                x: {
                    title: { display: true, text: 'Batch ID', color: 'rgba(255, 255, 255, 0.6)' },
                    grid: { display: false },
                    ticks: { color: 'rgba(255, 255, 255, 0.5)', maxTicksLimit: 30 }
                },
                y: {
                    title: { display: true, text: 'kg CO₂e / Batch', color: 'rgba(255, 255, 255, 0.6)' },
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: 'rgba(255, 255, 255, 0.5)' }
                }
            }
        },
        plugins: [{
            id: 'thresholdLine',
            afterDraw: function(chart) {
                const yScale = chart.scales.y;
                const xScale = chart.scales.x;
                const ctx = chart.ctx;
                
                // Convert value to pixel coordinate
                const yVal = yScale.getPixelForValue(state.regulatoryCarbonThreshold);
                
                ctx.save();
                ctx.beginPath();
                ctx.strokeStyle = 'rgba(255, 170, 0, 0.8)';
                ctx.lineWidth = 2;
                ctx.setLineDash([5, 5]);
                ctx.moveTo(xScale.left, yVal);
                ctx.lineTo(xScale.right, yVal);
                ctx.stroke();
                
                // Add label
                ctx.fillStyle = 'rgba(255, 170, 0, 0.9)';
                ctx.font = '11px Inter';
                ctx.fillText(`Target Limit: ${state.regulatoryCarbonThreshold.toFixed(1)} kg`, xScale.right - 130, yVal - 6);
                ctx.restore();
            }
        }]
    });
}

// ==========================================
// AI VOICE COPILOT INTERACTION LOGIC
// ==========================================

function toggleCopilot() {
    const widget = document.getElementById('copilot-widget');
    state.copilotOpen = !state.copilotOpen;
    if (state.copilotOpen) {
        widget.classList.add('open');
        const msgContainer = document.getElementById('copilot-messages');
        msgContainer.scrollTop = msgContainer.scrollHeight;
    } else {
        widget.classList.remove('open');
        if (state.audioPlayer) {
            state.audioPlayer.pause();
        }
        if (state.isRecording) {
            stopRecordingAndCancel();
        }
    }
}

function toggleMute() {
    state.isMuted = !state.isMuted;
    const muteBtn = document.getElementById('copilot-mute-btn');
    if (state.isMuted) {
        muteBtn.innerText = '🔇';
        muteBtn.title = "Unmute Responses";
        if (state.audioPlayer) {
            state.audioPlayer.pause();
        }
    } else {
        muteBtn.innerText = '🔊';
        muteBtn.title = "Mute Responses";
    }
}

function handleCopilotKey(event) {
    if (event.key === 'Enter') {
        sendCopilotText();
    }
}

function appendCopilotMessage(sender, text, isTranscription = false) {
    const container = document.getElementById('copilot-messages');
    const msgDiv = document.createElement('div');
    msgDiv.className = `copilot-msg ${sender}`;
    
    let contentHtml = '';
    if (isTranscription) {
        contentHtml += `<span class="msg-transcription-lbl">🎙️ Transcribed Query</span>`;
    }
    contentHtml += `<div class="msg-bubble">${text}</div>`;
    msgDiv.innerHTML = contentHtml;
    
    container.appendChild(msgDiv);
    container.scrollTop = container.scrollHeight;
}

async function toggleRecording() {
    if (state.isRecording) {
        stopRecording();
    } else {
        await startRecording();
    }
}

async function startRecording() {
    state.audioChunks = [];
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        state.isRecording = true;
        
        const micBtn = document.getElementById('copilot-mic-btn');
        micBtn.classList.add('recording');
        micBtn.title = "Stop Recording and Send";
        
        state.mediaRecorder = new MediaRecorder(stream);
        state.mediaRecorder.ondataavailable = event => {
            if (event.data.size > 0) {
                state.audioChunks.push(event.data);
            }
        };
        
        state.mediaRecorder.onstop = async () => {
            if (state.audioChunks.length === 0) return;
            
            const audioBlob = new Blob(state.audioChunks, { type: 'audio/wav' });
            sendCopilotVoice(audioBlob);
            
            stream.getTracks().forEach(track => track.stop());
        };
        
        state.mediaRecorder.start();
        showToast("Recording voice... speak now");
    } catch (e) {
        console.error("Failed to access microphone:", e);
        showToast("Error: Microphone access denied or unavailable.");
    }
}

function stopRecording() {
    if (state.mediaRecorder && state.isRecording) {
        state.mediaRecorder.stop();
        state.isRecording = false;
        
        const micBtn = document.getElementById('copilot-mic-btn');
        micBtn.classList.remove('recording');
        micBtn.title = "Record Voice Command";
    }
}

function stopRecordingAndCancel() {
    if (state.mediaRecorder && state.isRecording) {
        state.audioChunks = [];
        state.mediaRecorder.stop();
        state.isRecording = false;
        
        const micBtn = document.getElementById('copilot-mic-btn');
        micBtn.classList.remove('recording');
        micBtn.title = "Record Voice Command";
    }
}

async function sendCopilotVoice(audioBlob) {
    showTypingIndicator(true);
    
    const formData = new FormData();
    formData.append('file', audioBlob, 'query.wav');
    
    try {
        const response = await fetch('/api/copilot/voice', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error("Voice API Request failed");
        }
        
        const data = await response.json();
        
        appendCopilotMessage('user', data.user_query, true);
        appendCopilotMessage('assistant', data.ai_response);
        
        if (data.audio_base64 && !state.isMuted) {
            playBase64Audio(data.audio_base64);
        }
    } catch (e) {
        console.error(e);
        appendCopilotMessage('assistant', "Sorry, I had trouble processing your voice recording. Please check backend connection and try again.");
    } finally {
        showTypingIndicator(false);
    }
}

async function sendCopilotText() {
    const input = document.getElementById('copilot-text-input');
    const text = input.value.trim();
    if (!text) return;
    
    input.value = '';
    appendCopilotMessage('user', text);
    showTypingIndicator(true);
    
    try {
        const response = await fetch('/api/copilot/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt: text })
        });
        
        if (!response.ok) {
            throw new Error("Chat API request failed");
        }
        
        const data = await response.json();
        
        appendCopilotMessage('assistant', data.ai_response);
        
        if (data.audio_base64 && !state.isMuted) {
            playBase64Audio(data.audio_base64);
        }
    } catch (e) {
        console.error(e);
        appendCopilotMessage('assistant', "Sorry, I encountered an error searching for answers. Please check server.");
    } finally {
        showTypingIndicator(false);
    }
}

function showTypingIndicator(show) {
    const indicator = document.getElementById('copilot-typing');
    if (show) {
        indicator.classList.remove('hidden');
    } else {
        indicator.classList.add('hidden');
    }
    const container = document.getElementById('copilot-messages');
    container.scrollTop = container.scrollHeight;
}

function playBase64Audio(base64String) {
    if (state.audioPlayer) {
        state.audioPlayer.pause();
    }
    const audioUrl = `data:audio/mp3;base64,${base64String}`;
    state.audioPlayer = new Audio(audioUrl);
    state.audioPlayer.play().catch(e => {
        console.warn("Autoplay block or audio decode error:", e);
    });
}

