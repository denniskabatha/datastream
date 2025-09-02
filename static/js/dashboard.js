// Global variables
let marketChart = null;
let portfolioChart = null;
let currentData = [];
let refreshInterval = null;

// Chart.js default configuration
Chart.defaults.color = '#ffffff';
Chart.defaults.borderColor = 'rgba(51, 51, 102, 0.3)';

// Initialize dashboard
function initializeDashboard() {
    console.log('Initializing dashboard...');
    
    // Load initial data
    loadMarketData();
    loadSystemLogs();
    
    // Setup real-time updates every 30 seconds
    refreshInterval = setInterval(() => {
        loadMarketData();
        loadSystemLogs();
    }, 30000);
    
    // Setup search functionality
    setupSearch();
    
    // Setup chart symbol selector
    setupChartControls();
    
    // Show initial loading
    showLoading();
}

// Load market data from API
async function loadMarketData() {
    try {
        updateStatus('Loading market data...', 'loading');
        
        const response = await fetch('/api/market-data');
        const result = await response.json();
        
        if (result.success) {
            currentData = result.data;
            updateStatsCards(currentData);
            updateMarketTable(currentData);
            updateChartSymbolOptions(currentData);
            updateCharts(currentData);
            updateLastUpdateTime(result.timestamp);
            updateStatus('System Online', 'success');
        } else {
            throw new Error(result.error || 'Failed to load market data');
        }
    } catch (error) {
        console.error('Error loading market data:', error);
        updateStatus('Connection Error', 'error');
        showError('Failed to load market data: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Update statistics cards
function updateStatsCards(data) {
    const totalAssets = data.length;
    const gainers = data.filter(item => item.change > 0).length;
    const losers = data.filter(item => item.change < 0).length;
    
    document.getElementById('totalAssets').textContent = totalAssets;
    document.getElementById('totalGainers').textContent = gainers;
    document.getElementById('totalLosers').textContent = losers;
}

// Update market data table
function updateMarketTable(data) {
    const tbody = document.getElementById('marketDataBody');
    if (!tbody) return;
    
    tbody.innerHTML = '';
    
    data.forEach(item => {
        const row = document.createElement('tr');
        const changeClass = item.change > 0 ? 'price-positive' : item.change < 0 ? 'price-negative' : 'price-neutral';
        const changeIcon = item.change > 0 ? 'fa-arrow-up' : item.change < 0 ? 'fa-arrow-down' : 'fa-minus';
        
        row.innerHTML = `
            <td>
                <strong class="text-primary">${item.symbol}</strong>
            </td>
            <td class="text-muted">${item.name}</td>
            <td>
                <strong>$${formatNumber(item.price)}</strong>
            </td>
            <td class="${changeClass}">
                <i class="fas ${changeIcon} me-1"></i>
                ${formatNumber(item.change, true)}
            </td>
            <td class="${changeClass}">
                <strong>${formatNumber(item.change_percent, true)}%</strong>
            </td>
            <td class="text-muted">${formatVolume(item.volume)}</td>
            <td class="text-muted">${formatMarketCap(item.market_cap)}</td>
            <td>
                <button class="btn btn-sm cyber-btn" onclick="viewChart('${item.symbol}')">
                    <i class="fas fa-chart-line me-1"></i>Chart
                </button>
            </td>
        `;
        
        tbody.appendChild(row);
    });
}

// Update chart symbol options
function updateChartSymbolOptions(data) {
    const select = document.getElementById('chartSymbol');
    if (!select) return;
    
    // Clear existing options except the first one
    select.innerHTML = '<option value="">Select Symbol...</option>';
    
    data.forEach(item => {
        const option = document.createElement('option');
        option.value = item.symbol;
        option.textContent = `${item.symbol} - ${item.name}`;
        select.appendChild(option);
    });
    
    // Setup change event
    select.onchange = function() {
        if (this.value) {
            viewChart(this.value);
        }
    };
}

// Update charts
function updateCharts(data) {
    updatePortfolioChart(data);
    
    // Update market chart if a symbol is selected
    const selectedSymbol = document.getElementById('chartSymbol')?.value;
    if (selectedSymbol) {
        viewChart(selectedSymbol);
    }
}

// Update portfolio chart (pie chart)
function updatePortfolioChart(data) {
    const ctx = document.getElementById('portfolioChart');
    if (!ctx) return;
    
    // Destroy existing chart
    if (portfolioChart) {
        portfolioChart.destroy();
    }
    
    const colors = [
        '#00ffff', '#ff00ff', '#00ff00', '#ffff00', '#ff0080',
        '#8000ff', '#ff8000', '#0080ff', '#80ff00', '#ff0040'
    ];
    
    portfolioChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: data.map(item => item.symbol),
            datasets: [{
                data: data.map(item => Math.abs(item.market_cap || item.volume)),
                backgroundColor: colors.slice(0, data.length),
                borderColor: colors.slice(0, data.length).map(color => color + '80'),
                borderWidth: 2,
                hoverBorderWidth: 3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: '#ffffff',
                        padding: 15,
                        font: {
                            family: 'Courier New',
                            size: 11
                        }
                    }
                }
            },
            elements: {
                arc: {
                    borderAlign: 'inner'
                }
            }
        }
    });
}

// View chart for specific symbol
async function viewChart(symbol) {
    try {
        showLoading();
        
        const response = await fetch(`/api/historical-data/${symbol}`);
        const result = await response.json();
        
        if (result.success && result.data.length > 0) {
            updateMarketChart(result.data, symbol);
        } else {
            // If no historical data, show current price as a single point
            const currentItem = currentData.find(item => item.symbol === symbol);
            if (currentItem) {
                const mockHistorical = [{
                    timestamp: currentItem.timestamp,
                    price: currentItem.price,
                    symbol: currentItem.symbol
                }];
                updateMarketChart(mockHistorical, symbol);
            }
        }
    } catch (error) {
        console.error('Error loading historical data:', error);
        showError('Failed to load chart data for ' + symbol);
    } finally {
        hideLoading();
    }
}

// Update market chart (line chart)
function updateMarketChart(data, symbol) {
    const ctx = document.getElementById('marketChart');
    if (!ctx) return;
    
    // Destroy existing chart
    if (marketChart) {
        marketChart.destroy();
    }
    
    const labels = data.map(item => new Date(item.timestamp).toLocaleTimeString());
    const prices = data.map(item => item.price);
    
    marketChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: `${symbol} Price`,
                data: prices,
                borderColor: '#00ffff',
                backgroundColor: 'rgba(0, 255, 255, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#00ffff',
                pointBorderColor: '#ffffff',
                pointHoverBackgroundColor: '#ffffff',
                pointHoverBorderColor: '#00ffff',
                pointRadius: 4,
                pointHoverRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    grid: {
                        color: 'rgba(51, 51, 102, 0.3)'
                    },
                    ticks: {
                        color: '#ffffff',
                        font: {
                            family: 'Courier New'
                        }
                    }
                },
                y: {
                    grid: {
                        color: 'rgba(51, 51, 102, 0.3)'
                    },
                    ticks: {
                        color: '#ffffff',
                        font: {
                            family: 'Courier New'
                        },
                        callback: function(value) {
                            return '$' + formatNumber(value);
                        }
                    }
                }
            },
            plugins: {
                legend: {
                    labels: {
                        color: '#ffffff',
                        font: {
                            family: 'Courier New'
                        }
                    }
                }
            },
            elements: {
                line: {
                    borderJoinStyle: 'round'
                }
            }
        }
    });
}

// Load system logs
async function loadSystemLogs() {
    try {
        const response = await fetch('/api/scrape-logs');
        const result = await response.json();
        
        if (result.success) {
            updateSystemLogs(result.data);
        }
    } catch (error) {
        console.error('Error loading system logs:', error);
    }
}

// Update system logs display
function updateSystemLogs(logs) {
    const container = document.getElementById('systemLogs');
    if (!container) return;
    
    if (logs.length === 0) {
        container.innerHTML = '<div class="text-muted text-center py-3">No system logs available</div>';
        return;
    }
    
    container.innerHTML = '';
    
    logs.forEach(log => {
        const logEntry = document.createElement('div');
        logEntry.className = `log-entry log-${log.status}`;
        
        const timestamp = new Date(log.timestamp).toLocaleString();
        
        logEntry.innerHTML = `
            <div class="d-flex justify-content-between align-items-start">
                <div>
                    <div class="log-source">${log.source}</div>
                    <div class="log-message">${log.message}</div>
                    <div class="log-timestamp">
                        <i class="fas fa-clock me-1"></i>${timestamp}
                        ${log.records_scraped > 0 ? `• ${log.records_scraped} records` : ''}
                    </div>
                </div>
                <div class="status-badge">
                    <i class="fas fa-${log.status === 'success' ? 'check-circle text-success' : 'exclamation-circle text-danger'}"></i>
                </div>
            </div>
        `;
        
        container.appendChild(logEntry);
    });
}

// Setup search functionality
function setupSearch() {
    const searchInput = document.getElementById('searchInput');
    if (!searchInput) return;
    
    searchInput.addEventListener('input', function() {
        const searchTerm = this.value.toLowerCase();
        const filteredData = currentData.filter(item => 
            item.symbol.toLowerCase().includes(searchTerm) ||
            item.name.toLowerCase().includes(searchTerm)
        );
        updateMarketTable(filteredData);
    });
}

// Setup chart controls
function setupChartControls() {
    // Already handled in updateChartSymbolOptions
}

// Refresh data manually
async function refreshData() {
    const refreshBtn = document.querySelector('.btn-refresh');
    if (refreshBtn) {
        refreshBtn.innerHTML = '<i class="fas fa-sync-alt fa-spin me-1"></i>Refreshing...';
        refreshBtn.disabled = true;
    }
    
    try {
        // Trigger immediate scraping
        await fetch('/api/scrape-now');
        
        // Wait a moment then reload data
        setTimeout(async () => {
            await loadMarketData();
            await loadSystemLogs();
            
            if (refreshBtn) {
                refreshBtn.innerHTML = '<i class="fas fa-sync-alt me-1"></i>Refresh';
                refreshBtn.disabled = false;
            }
        }, 2000);
        
    } catch (error) {
        console.error('Error refreshing data:', error);
        if (refreshBtn) {
            refreshBtn.innerHTML = '<i class="fas fa-sync-alt me-1"></i>Refresh';
            refreshBtn.disabled = false;
        }
    }
}

// Utility functions
function formatNumber(value, showSign = false) {
    if (value === null || value === undefined) return '--';
    const formatted = Math.abs(value) < 1 ? value.toFixed(4) : value.toFixed(2);
    return showSign && value > 0 ? '+' + formatted : formatted;
}

function formatVolume(volume) {
    if (!volume) return '--';
    if (volume >= 1e9) return (volume / 1e9).toFixed(1) + 'B';
    if (volume >= 1e6) return (volume / 1e6).toFixed(1) + 'M';
    if (volume >= 1e3) return (volume / 1e3).toFixed(1) + 'K';
    return volume.toString();
}

function formatMarketCap(marketCap) {
    if (!marketCap) return '--';
    if (marketCap >= 1e12) return '$' + (marketCap / 1e12).toFixed(1) + 'T';
    if (marketCap >= 1e9) return '$' + (marketCap / 1e9).toFixed(1) + 'B';
    if (marketCap >= 1e6) return '$' + (marketCap / 1e6).toFixed(1) + 'M';
    return '$' + marketCap.toLocaleString();
}

function updateLastUpdateTime(timestamp) {
    const element = document.getElementById('lastUpdate');
    if (element) {
        const date = new Date(timestamp);
        element.textContent = date.toLocaleTimeString();
    }
}

function updateStatus(message, type) {
    const statusText = document.querySelector('.status-text');
    const statusDot = document.querySelector('.status-dot');
    
    if (statusText) statusText.textContent = message;
    
    if (statusDot) {
        statusDot.className = 'fas fa-circle status-dot';
        switch (type) {
            case 'success':
                statusDot.style.color = 'var(--cyber-accent)';
                break;
            case 'error':
                statusDot.style.color = 'var(--cyber-danger)';
                break;
            case 'loading':
                statusDot.style.color = 'var(--cyber-warning)';
                break;
        }
    }
}

function showLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.style.display = 'flex';
    }
}

function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.style.display = 'none';
    }
}

function showError(message) {
    console.error(message);
    // You could implement a toast notification here
    alert('Error: ' + message);
}

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
    }
});

// Export functions for global access
window.refreshData = refreshData;
window.viewChart = viewChart;
window.initializeDashboard = initializeDashboard;
