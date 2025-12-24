import { useState, useEffect } from 'react'
import './App.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8001'

function App() {
  const [imageName, setImageName] = useState('')
  const [scans, setScans] = useState([])
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [selectedScan, setSelectedScan] = useState(null)
  const [filterStatus, setFilterStatus] = useState('all')
  const [sortBy, setSortBy] = useState('date-desc')

  useEffect(() => {
    fetchScans()
    // Poll every 5 seconds for updates
    const interval = setInterval(fetchScans, 5000)
    return () => clearInterval(interval)
  }, [])

  // Normalize API payloads so the UI can rely on *_count fields even if the API uses shorter keys
  const normalizeScan = (item) => ({
    ...item,
    critical_count: item.critical_count ?? item.critical ?? 0,
    high_count: item.high_count ?? item.high ?? 0,
    medium_count: item.medium_count ?? item.medium ?? 0,
    low_count: item.low_count ?? item.low ?? 0,
    total_vulnerabilities: item.total_vulnerabilities ?? 0
  })

  const fetchScans = async () => {
    try {
      setLoading(true)
      setError('')
      const response = await fetch(`${API_URL}/history`)
      if (!response.ok) {
        throw new Error(`API error: ${response.status}`)
      }
      const data = await response.json()
      const normalized = Array.isArray(data) ? data.map(normalizeScan) : []
      setScans(normalized)
    } catch (error) {
      console.error('Error fetching scans:', error)
      setError('Failed to load scans. Please check your connection.')
      setScans([])
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!imageName.trim()) return

    try {
      setSubmitting(true)
      setError('')
      const response = await fetch(`${API_URL}/scan?image_name=${encodeURIComponent(imageName)}`, {
        method: 'POST'
      })
      if (!response.ok) {
        throw new Error(`API error: ${response.status}`)
      }
      const data = await response.json()
      console.log('Scan submitted:', data)
      setImageName('')
      // Refresh scans after a short delay
      setTimeout(fetchScans, 1000)
    } catch (error) {
      console.error('Error submitting scan:', error)
      setError('Failed to submit scan. Please check your input and try again.')
    } finally {
      setSubmitting(false)
    }
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'done':
        return '#10b981'
      case 'processing':
        return '#f59e0b'
      case 'failed':
        return '#ef4444'
      default:
        return '#6b7280'
    }
  }

  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'critical':
        return '#dc2626'
      case 'high':
        return '#ea580c'
      case 'medium':
        return '#f59e0b'
      case 'low':
        return '#10b981'
      default:
        return '#6b7280'
    }
  }

  const getStatistics = () => {
    return {
      total: scans.length,
      completed: scans.filter(s => s.status === 'done').length,
      processing: scans.filter(s => s.status === 'processing').length,
      failed: scans.filter(s => s.status === 'failed').length,
      totalVulnerabilities: scans.reduce((sum, s) => sum + (s.total_vulnerabilities || 0), 0),
      criticalCount: scans.reduce((sum, s) => sum + (s.critical_count || 0), 0),
      highCount: scans.reduce((sum, s) => sum + (s.high_count || 0), 0)
    }
  }

  const filterAndSortScans = () => {
    let filtered = scans
    
    if (filterStatus !== 'all') {
      filtered = filtered.filter(s => s.status === filterStatus)
    }
    
    const sorted = [...filtered].sort((a, b) => {
      switch (sortBy) {
        case 'date-desc':
          return new Date(b.scan_date || 0) - new Date(a.scan_date || 0)
        case 'date-asc':
          return new Date(a.scan_date || 0) - new Date(b.scan_date || 0)
        case 'name-asc':
          return (a.image_name || '').localeCompare(b.image_name || '')
        case 'name-desc':
          return (b.image_name || '').localeCompare(a.image_name || '')
        case 'vulns-desc':
          return (b.total_vulnerabilities || 0) - (a.total_vulnerabilities || 0)
        case 'vulns-asc':
          return (a.total_vulnerabilities || 0) - (b.total_vulnerabilities || 0)
        default:
          return 0
      }
    })
    
    return sorted
  }

  const getRiskLevel = (scan) => {
    if (scan.status !== 'done') return 'unknown'
    if (scan.critical_count > 0) return 'critical'
    if (scan.high_count > 0) return 'high'
    if (scan.medium_count > 0) return 'medium'
    return 'low'
  }

  const stats = getStatistics()
  const filteredScans = filterAndSortScans()

  return (
    <div className="app">
      <header className="header">
        <h1>🔒 Container Vulnerability Scanner</h1>
        <p>Scan Docker images for known CVEs using Trivy</p>
      </header>

      <main className="main">
        <section className="statistics-section">
          <div className="stat-card">
            <div className="stat-value">{stats.total}</div>
            <div className="stat-label">Total Scans</div>
          </div>
          <div className="stat-card completed">
            <div className="stat-value">{stats.completed}</div>
            <div className="stat-label">Completed</div>
          </div>
          <div className="stat-card processing">
            <div className="stat-value">{stats.processing}</div>
            <div className="stat-label">Processing</div>
          </div>
          <div className="stat-card failed">
            <div className="stat-value">{stats.failed}</div>
            <div className="stat-label">Failed</div>
          </div>
          <div className="stat-card critical">
            <div className="stat-value">{stats.criticalCount}</div>
            <div className="stat-label">Critical Vulns</div>
          </div>
          <div className="stat-card total-vulns">
            <div className="stat-value">{stats.totalVulnerabilities}</div>
            <div className="stat-label">Total Vulns</div>
          </div>
        </section>

        {error && (
          <div className="error-banner">
            <span>⚠️ {error}</span>
            <button onClick={() => setError('')} className="close-error">×</button>
          </div>
        )}

        <section className="scan-form-section">
          <h2>New Scan</h2>
          <form onSubmit={handleSubmit} className="scan-form">
            <input
              type="text"
              value={imageName}
              onChange={(e) => setImageName(e.target.value)}
              placeholder="Enter Docker image name (e.g., nginx:latest, python:3.11)"
              className="image-input"
              disabled={submitting}
            />
            <button
              type="submit"
              disabled={submitting || !imageName.trim()}
              className="submit-button"
            >
              {submitting ? 'Submitting...' : 'Start Scan'}
            </button>
          </form>
        </section>

        <section className="controls-section">
          <div className="control-group">
            <label htmlFor="filter-status">Filter by Status:</label>
            <select
              id="filter-status"
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value)}
              className="select-control"
            >
              <option value="all">All Scans</option>
              <option value="done">Completed</option>
              <option value="processing">Processing</option>
              <option value="failed">Failed</option>
            </select>
          </div>
          <div className="control-group">
            <label htmlFor="sort-by">Sort by:</label>
            <select
              id="sort-by"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="select-control"
            >
              <option value="date-desc">Newest First</option>
              <option value="date-asc">Oldest First</option>
              <option value="name-asc">Image Name (A-Z)</option>
              <option value="name-desc">Image Name (Z-A)</option>
              <option value="vulns-desc">Most Vulnerabilities</option>
              <option value="vulns-asc">Least Vulnerabilities</option>
            </select>
          </div>
          <div className="result-count">
            {filteredScans.length} scan{filteredScans.length !== 1 ? 's' : ''} found
          </div>
        </section>

        <section className="scans-section">
          <h2>Scan History</h2>
          {loading && filteredScans.length === 0 ? (
            <div className="loading">Loading scans...</div>
          ) : filteredScans.length === 0 ? (
            <div className="empty-state">
              {scans.length === 0 
                ? 'No scans yet. Submit a scan to get started!'
                : 'No scans match your filters.'}
            </div>
          ) : (
            <div className="scans-grid">
              {filteredScans.map((scan) => (
                <div 
                  key={scan.id} 
                  className={`scan-card ${getRiskLevel(scan)}`}
                  onClick={() => setSelectedScan(scan)}
                >
                  <div className="scan-header">
                    <h3 className="scan-image" title={scan.image_name}>{scan.image_name}</h3>
                    <span
                      className="status-badge"
                      style={{ backgroundColor: getStatusColor(scan.status) }}
                    >
                      {scan.status}
                    </span>
                  </div>
                  
                  <div className="scan-meta">
                    <span className="scan-date">
                      {scan.scan_date ? new Date(scan.scan_date).toLocaleString() : 'N/A'}
                    </span>
                    <span className="scan-id">ID: {scan.id}</span>
                  </div>

                  {scan.status === 'done' && (
                    <div className="vulnerabilities">
                      <div className="vuln-summary">
                        <div className="vuln-total">
                          <span className="vuln-label">Total Vulnerabilities:</span>
                          <span className="vuln-value">{scan.total_vulnerabilities || 0}</span>
                        </div>
                      </div>
                      <div className="vuln-breakdown">
                        <div
                          className="vuln-item critical"
                          style={{ '--severity-color': getSeverityColor('critical') }}
                        >
                          <span className="vuln-count">{scan.critical_count || 0}</span>
                          <span className="vuln-label">Critical</span>
                        </div>
                        <div
                          className="vuln-item high"
                          style={{ '--severity-color': getSeverityColor('high') }}
                        >
                          <span className="vuln-count">{scan.high_count || 0}</span>
                          <span className="vuln-label">High</span>
                        </div>
                        <div
                          className="vuln-item medium"
                          style={{ '--severity-color': getSeverityColor('medium') }}
                        >
                          <span className="vuln-count">{scan.medium_count || 0}</span>
                          <span className="vuln-label">Medium</span>
                        </div>
                        <div
                          className="vuln-item low"
                          style={{ '--severity-color': getSeverityColor('low') }}
                        >
                          <span className="vuln-count">{scan.low_count || 0}</span>
                          <span className="vuln-label">Low</span>
                        </div>
                      </div>
                    </div>
                  )}

                  {scan.status === 'processing' && (
                    <div className="processing-indicator">
                      <div className="spinner"></div>
                      <span>Scanning in progress...</span>
                    </div>
                  )}

                  {scan.status === 'failed' && (
                    <div className="failed-indicator">
                      <span>❌ Scan failed</span>
                    </div>
                  )}

                  <div className="card-footer">
                    <span className="view-details">View Details →</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </main>

      {selectedScan && (
        <div className="modal-overlay" onClick={() => setSelectedScan(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>{selectedScan.image_name}</h2>
              <button 
                className="modal-close"
                onClick={() => setSelectedScan(null)}
              >
                ×
              </button>
            </div>
            
            <div className="modal-body">
              <div className="detail-row">
                <span className="detail-label">Status:</span>
                <span 
                  className="detail-value status"
                  style={{ color: getStatusColor(selectedScan.status) }}
                >
                  {selectedScan.status.toUpperCase()}
                </span>
              </div>
              
              <div className="detail-row">
                <span className="detail-label">Scan ID:</span>
                <span className="detail-value">{selectedScan.id}</span>
              </div>
              
              <div className="detail-row">
                <span className="detail-label">Scan Date:</span>
                <span className="detail-value">
                  {selectedScan.scan_date 
                    ? new Date(selectedScan.scan_date).toLocaleString()
                    : 'N/A'}
                </span>
              </div>

              {selectedScan.status === 'done' && (
                <>
                  <div className="detail-divider"></div>
                  <h3 className="modal-subtitle">Vulnerability Details</h3>
                  
                  <div className="detail-grid">
                    <div className="detail-item critical">
                      <div className="detail-count">{selectedScan.critical_count || 0}</div>
                      <div className="detail-name">Critical</div>
                    </div>
                    <div className="detail-item high">
                      <div className="detail-count">{selectedScan.high_count || 0}</div>
                      <div className="detail-name">High</div>
                    </div>
                    <div className="detail-item medium">
                      <div className="detail-count">{selectedScan.medium_count || 0}</div>
                      <div className="detail-name">Medium</div>
                    </div>
                    <div className="detail-item low">
                      <div className="detail-count">{selectedScan.low_count || 0}</div>
                      <div className="detail-name">Low</div>
                    </div>
                  </div>

                  <div className="total-vuln-box">
                    <span className="total-vuln-label">Total Vulnerabilities:</span>
                    <span className="total-vuln-count">{selectedScan.total_vulnerabilities || 0}</span>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default App
