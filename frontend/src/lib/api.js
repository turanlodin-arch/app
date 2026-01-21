import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  getMe: () => api.get('/auth/me'),
};

// Projects API
export const projectsAPI = {
  create: (data) => api.post('/projects', data),
  getAll: () => api.get('/projects'),
  getOne: (id) => api.get(`/projects/${id}`),
  update: (id, data) => api.patch(`/projects/${id}`, data),
  delete: (id) => api.delete(`/projects/${id}`),
};

// Wizard API
export const wizardAPI = {
  save: (data) => api.post('/wizard/save', data),
  getData: (projectId) => api.get(`/wizard/${projectId}`),
  updateStep: (projectId, stepNumber) => api.patch(`/wizard/${projectId}/step/${stepNumber}`),
  getHints: () => api.get('/wizard/hints'),
};

// Outcomes API
export const outcomesAPI = {
  create: (data) => api.post('/outcomes', data),
  getByProject: (projectId) => api.get(`/outcomes/${projectId}`),
  delete: (id) => api.delete(`/outcomes/${id}`),
};

// Strategic Goals API
export const strategicGoalsAPI = {
  create: (data) => api.post('/strategic-goals', data),
  getByOutcome: (outcomeId) => api.get(`/strategic-goals/${outcomeId}`),
  delete: (id) => api.delete(`/strategic-goals/${id}`),
};

// Mechanisms API (Step E)
export const mechanismsAPI = {
  create: (data) => api.post('/mechanisms', data),
  getByGoal: (strategicGoalId) => api.get(`/mechanisms/${strategicGoalId}`),
  delete: (id) => api.delete(`/mechanisms/${id}`),
};

// Year Goals API (Step F)
export const yearGoalsAPI = {
  create: (data) => api.post('/year-goals', data),
  getByGoal: (strategicGoalId) => api.get(`/year-goals/${strategicGoalId}`),
  delete: (id) => api.delete(`/year-goals/${id}`),
};

// Interventions API (Step G)
export const interventionsAPI = {
  create: (data) => api.post('/interventions', data),
  getByYearGoal: (yearGoalId) => api.get(`/interventions/${yearGoalId}`),
  delete: (id) => api.delete(`/interventions/${id}`),
};

// Indicators API (Step H)
export const indicatorsAPI = {
  create: (data) => api.post('/indicators', data),
  getByYearGoal: (yearGoalId) => api.get(`/indicators/${yearGoalId}`),
  delete: (id) => api.delete(`/indicators/${id}`),
};

// AI API v2
export const aiAPI = {
  coach: (data) => api.post('/ai/coach', data),
  validate: (data) => api.post('/ai/validate', data),
  generate: (projectId) => api.post('/ai/generate', { project_id: projectId }),
};

// Open Points API
export const openPointsAPI = {
  getByProject: (projectId) => api.get(`/open-points/${projectId}`),
  update: (pointId, data) => api.patch(`/open-points/${pointId}`, data),
};

// Validation Runs API
export const validationRunsAPI = {
  getByProject: (projectId, stepKey) => {
    const params = stepKey ? `?step_key=${stepKey}` : '';
    return api.get(`/validation-runs/${projectId}${params}`);
  },
};

// Export API
export const exportAPI = {
  json: (projectId) => api.get(`/export/${projectId}/json`),
  pdf: (projectId) => api.get(`/export/${projectId}/pdf`, { responseType: 'blob' }),
  checkReadiness: (projectId) => api.get(`/export/${projectId}/readiness`),
};

// P&C Reference Data API (Admin)
export const adminAPI = {
  // Domains
  getDomains: () => api.get('/admin/domains'),
  createDomain: (data) => api.post('/admin/domains', data),
  deleteDomain: (id) => api.delete(`/admin/domains/${id}`),
  
  // Policy Fields
  getPolicyFields: (domainId) => api.get(`/admin/policy-fields${domainId ? `?domain_id=${domainId}` : ''}`),
  createPolicyField: (data) => api.post('/admin/policy-fields', data),
  deletePolicyField: (id) => api.delete(`/admin/policy-fields/${id}`),
  
  // Departments
  getDepartments: () => api.get('/admin/departments'),
  createDepartment: (data) => api.post('/admin/departments', data),
  deleteDepartment: (id) => api.delete(`/admin/departments/${id}`),
  
  // Teams
  getTeams: (departmentId) => api.get(`/admin/teams${departmentId ? `?department_id=${departmentId}` : ''}`),
  createTeam: (data) => api.post('/admin/teams', data),
  deleteTeam: (id) => api.delete(`/admin/teams/${id}`),
  
  // Programs
  getPrograms: () => api.get('/admin/programs'),
  createProgram: (data) => api.post('/admin/programs', data),
  deleteProgram: (id) => api.delete(`/admin/programs/${id}`),
  
  // SubPrograms
  getSubPrograms: (programId) => api.get(`/admin/subprograms${programId ? `?program_id=${programId}` : ''}`),
  createSubProgram: (data) => api.post('/admin/subprograms', data),
  deleteSubProgram: (id) => api.delete(`/admin/subprograms/${id}`),
  
  // Seed Data
  seedData: (includeSeedData = true) => api.post('/admin/seed-data', { include_seed_data: includeSeedData }),
  
  // Migration
  migrateProjects: () => api.post('/admin/migrate-projects'),
};

// P&C Status API
export const pcAPI = {
  getProjectStatus: (projectId) => api.get(`/projects/${projectId}/pc-status`),
};

// Generate Center API
export const generateAPI = {
  // Get generation status
  getStatus: (projectId) => api.get(`/generate/${projectId}/status`),
  
  // Generate multiple outputs
  generateMulti: (data) => api.post('/generate/multi', data),
  
  // Export specific output (POST endpoint)
  exportOutput: (projectId, outputType, format) => 
    api.post(`/generate/${projectId}/export/${outputType}/${format}`, {}, {
      responseType: format === 'json' ? 'json' : 'blob'
    }),
  
  // Export as PDF
  exportPdf: (projectId, outputType) => 
    api.post(`/generate/${projectId}/export/${outputType}/pdf`, {}, { responseType: 'blob' }),
  
  // Export as DOCX
  exportDocx: (projectId, outputType) => 
    api.post(`/generate/${projectId}/export/${outputType}/docx`, {}, { responseType: 'blob' }),
  
  // Export as XLSX
  exportXlsx: (projectId) => 
    api.post(`/generate/${projectId}/export/goal_tree_matrix/xlsx`, {}, { responseType: 'blob' }),
};

export default api;
