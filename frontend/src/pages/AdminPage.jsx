import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { adminAPI } from '../lib/api';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Badge } from '../components/ui/badge';
import { Separator } from '../components/ui/separator';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter, DialogClose } from '../components/ui/dialog';
import { 
  ArrowLeft, Plus, Trash2, Building2, Users, Briefcase, FolderTree, 
  Settings, Database, Loader2, CheckCircle2, RefreshCw, Home
} from 'lucide-react';
import { toast } from 'sonner';

export default function AdminPage() {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('domains');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  
  // Reference data state
  const [domains, setDomains] = useState([]);
  const [policyFields, setPolicyFields] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [teams, setTeams] = useState([]);
  const [programs, setPrograms] = useState([]);
  const [subPrograms, setSubPrograms] = useState([]);
  
  // Filter state
  const [selectedDomainFilter, setSelectedDomainFilter] = useState('all');
  const [selectedDeptFilter, setSelectedDeptFilter] = useState('all');
  const [selectedProgFilter, setSelectedProgFilter] = useState('all');
  
  // New item forms
  const [newDomain, setNewDomain] = useState({ name: '', description: '' });
  const [newPolicyField, setNewPolicyField] = useState({ domain_id: '', name: '', description: '' });
  const [newDepartment, setNewDepartment] = useState({ name: '', description: '' });
  const [newTeam, setNewTeam] = useState({ department_id: '', name: '', description: '' });
  const [newProgram, setNewProgram] = useState({ name: '', code: '', description: '' });
  const [newSubProgram, setNewSubProgram] = useState({ program_id: '', name: '', code: '', description: '' });

  useEffect(() => {
    loadAllData();
  }, []);

  const loadAllData = async () => {
    setLoading(true);
    try {
      const [domainsRes, policyFieldsRes, deptsRes, teamsRes, progsRes, subProgsRes] = await Promise.all([
        adminAPI.getDomains(),
        adminAPI.getPolicyFields(),
        adminAPI.getDepartments(),
        adminAPI.getTeams(),
        adminAPI.getPrograms(),
        adminAPI.getSubPrograms()
      ]);
      
      setDomains(domainsRes.data || []);
      setPolicyFields(policyFieldsRes.data || []);
      setDepartments(deptsRes.data || []);
      setTeams(teamsRes.data || []);
      setPrograms(progsRes.data || []);
      setSubPrograms(subProgsRes.data || []);
    } catch (error) {
      console.error('Failed to load reference data:', error);
      toast.error('Kon referentiedata niet laden');
    } finally {
      setLoading(false);
    }
  };

  // CRUD Handlers
  const handleCreateDomain = async () => {
    if (!newDomain.name.trim()) return;
    setSaving(true);
    try {
      await adminAPI.createDomain(newDomain);
      setNewDomain({ name: '', description: '' });
      await loadAllData();
      toast.success('Domein toegevoegd');
    } catch (error) {
      toast.error('Kon domein niet toevoegen');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteDomain = async (id) => {
    if (!confirm('Weet u zeker dat u dit domein wilt verwijderen? Alle gekoppelde beleidsvelden worden ook verwijderd.')) return;
    try {
      await adminAPI.deleteDomain(id);
      await loadAllData();
      toast.success('Domein verwijderd');
    } catch (error) {
      toast.error('Kon domein niet verwijderen');
    }
  };

  const handleCreatePolicyField = async () => {
    if (!newPolicyField.name.trim() || !newPolicyField.domain_id) return;
    setSaving(true);
    try {
      await adminAPI.createPolicyField(newPolicyField);
      setNewPolicyField({ domain_id: '', name: '', description: '' });
      await loadAllData();
      toast.success('Beleidsveld toegevoegd');
    } catch (error) {
      toast.error('Kon beleidsveld niet toevoegen');
    } finally {
      setSaving(false);
    }
  };

  const handleDeletePolicyField = async (id) => {
    if (!confirm('Weet u zeker dat u dit beleidsveld wilt verwijderen?')) return;
    try {
      await adminAPI.deletePolicyField(id);
      await loadAllData();
      toast.success('Beleidsveld verwijderd');
    } catch (error) {
      toast.error('Kon beleidsveld niet verwijderen');
    }
  };

  const handleCreateDepartment = async () => {
    if (!newDepartment.name.trim()) return;
    setSaving(true);
    try {
      await adminAPI.createDepartment(newDepartment);
      setNewDepartment({ name: '', description: '' });
      await loadAllData();
      toast.success('Afdeling toegevoegd');
    } catch (error) {
      toast.error('Kon afdeling niet toevoegen');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteDepartment = async (id) => {
    if (!confirm('Weet u zeker dat u deze afdeling wilt verwijderen? Alle gekoppelde teams worden ook verwijderd.')) return;
    try {
      await adminAPI.deleteDepartment(id);
      await loadAllData();
      toast.success('Afdeling verwijderd');
    } catch (error) {
      toast.error('Kon afdeling niet verwijderen');
    }
  };

  const handleCreateTeam = async () => {
    if (!newTeam.name.trim() || !newTeam.department_id) return;
    setSaving(true);
    try {
      await adminAPI.createTeam(newTeam);
      setNewTeam({ department_id: '', name: '', description: '' });
      await loadAllData();
      toast.success('Team toegevoegd');
    } catch (error) {
      toast.error('Kon team niet toevoegen');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteTeam = async (id) => {
    if (!confirm('Weet u zeker dat u dit team wilt verwijderen?')) return;
    try {
      await adminAPI.deleteTeam(id);
      await loadAllData();
      toast.success('Team verwijderd');
    } catch (error) {
      toast.error('Kon team niet verwijderen');
    }
  };

  const handleCreateProgram = async () => {
    if (!newProgram.name.trim()) return;
    setSaving(true);
    try {
      await adminAPI.createProgram(newProgram);
      setNewProgram({ name: '', code: '', description: '' });
      await loadAllData();
      toast.success('Programma toegevoegd');
    } catch (error) {
      toast.error('Kon programma niet toevoegen');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteProgram = async (id) => {
    if (!confirm('Weet u zeker dat u dit programma wilt verwijderen? Alle gekoppelde subprogrammas worden ook verwijderd.')) return;
    try {
      await adminAPI.deleteProgram(id);
      await loadAllData();
      toast.success('Programma verwijderd');
    } catch (error) {
      toast.error('Kon programma niet verwijderen');
    }
  };

  const handleCreateSubProgram = async () => {
    if (!newSubProgram.name.trim() || !newSubProgram.program_id) return;
    setSaving(true);
    try {
      await adminAPI.createSubProgram(newSubProgram);
      setNewSubProgram({ program_id: '', name: '', code: '', description: '' });
      await loadAllData();
      toast.success('Subprogramma toegevoegd');
    } catch (error) {
      toast.error('Kon subprogramma niet toevoegen');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteSubProgram = async (id) => {
    if (!confirm('Weet u zeker dat u dit subprogramma wilt verwijderen?')) return;
    try {
      await adminAPI.deleteSubProgram(id);
      await loadAllData();
      toast.success('Subprogramma verwijderd');
    } catch (error) {
      toast.error('Kon subprogramma niet verwijderen');
    }
  };

  const handleSeedData = async () => {
    if (!confirm('Wilt u de standaard referentiedata (Gemeente NL - basis) laden?')) return;
    setSaving(true);
    try {
      const res = await adminAPI.seedData(true);
      if (res.data.seeded) {
        toast.success('Referentiedata geladen');
        await loadAllData();
      } else {
        toast.info(res.data.message);
      }
    } catch (error) {
      toast.error('Kon seeddata niet laden');
    } finally {
      setSaving(false);
    }
  };

  // Filter helpers
  const filteredPolicyFields = selectedDomainFilter === 'all' 
    ? policyFields 
    : policyFields.filter(pf => pf.domain_id === selectedDomainFilter);
  
  const filteredTeams = selectedDeptFilter === 'all'
    ? teams
    : teams.filter(t => t.department_id === selectedDeptFilter);
  
  const filteredSubPrograms = selectedProgFilter === 'all'
    ? subPrograms
    : subPrograms.filter(sp => sp.program_id === selectedProgFilter);

  const getDomainName = (id) => domains.find(d => d.id === id)?.name || 'Onbekend';
  const getDeptName = (id) => departments.find(d => d.id === id)?.name || 'Onbekend';
  const getProgName = (id) => programs.find(p => p.id === id)?.name || 'Onbekend';

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-sky-50 to-slate-100 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-blue-900" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-sky-50 to-slate-100">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 shadow-sm">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button variant="ghost" size="icon" onClick={() => navigate('/dashboard')} data-testid="back-to-dashboard">
              <ArrowLeft className="w-5 h-5" />
            </Button>
            <div className="flex items-center gap-2">
              <Settings className="w-6 h-6 text-blue-900" />
              <h1 className="text-xl font-bold text-blue-900">P&C Referentiedata Beheer</h1>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Button variant="outline" onClick={loadAllData} disabled={loading}>
              <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
              Vernieuwen
            </Button>
            <Button onClick={handleSeedData} disabled={saving} className="bg-green-600 hover:bg-green-700">
              <Database className="w-4 h-4 mr-2" />
              Seeddata Laden
            </Button>
          </div>
        </div>
      </header>

      {/* Stats Bar */}
      <div className="max-w-7xl mx-auto px-6 py-4">
        <div className="grid grid-cols-6 gap-4">
          <Card className="bg-blue-50 border-blue-200">
            <CardContent className="p-4 text-center">
              <div className="text-2xl font-bold text-blue-900">{domains.length}</div>
              <div className="text-sm text-blue-700">Domeinen</div>
            </CardContent>
          </Card>
          <Card className="bg-purple-50 border-purple-200">
            <CardContent className="p-4 text-center">
              <div className="text-2xl font-bold text-purple-900">{policyFields.length}</div>
              <div className="text-sm text-purple-700">Beleidsvelden</div>
            </CardContent>
          </Card>
          <Card className="bg-green-50 border-green-200">
            <CardContent className="p-4 text-center">
              <div className="text-2xl font-bold text-green-900">{departments.length}</div>
              <div className="text-sm text-green-700">Afdelingen</div>
            </CardContent>
          </Card>
          <Card className="bg-teal-50 border-teal-200">
            <CardContent className="p-4 text-center">
              <div className="text-2xl font-bold text-teal-900">{teams.length}</div>
              <div className="text-sm text-teal-700">Teams</div>
            </CardContent>
          </Card>
          <Card className="bg-orange-50 border-orange-200">
            <CardContent className="p-4 text-center">
              <div className="text-2xl font-bold text-orange-900">{programs.length}</div>
              <div className="text-sm text-orange-700">Programmas</div>
            </CardContent>
          </Card>
          <Card className="bg-pink-50 border-pink-200">
            <CardContent className="p-4 text-center">
              <div className="text-2xl font-bold text-pink-900">{subPrograms.length}</div>
              <div className="text-sm text-pink-700">Subprogrammas</div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-6 pb-8">
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="grid grid-cols-6 w-full mb-6">
            <TabsTrigger value="domains" className="flex items-center gap-2">
              <Building2 className="w-4 h-4" /> Domeinen
            </TabsTrigger>
            <TabsTrigger value="policyfields" className="flex items-center gap-2">
              <FolderTree className="w-4 h-4" /> Beleidsvelden
            </TabsTrigger>
            <TabsTrigger value="departments" className="flex items-center gap-2">
              <Users className="w-4 h-4" /> Afdelingen
            </TabsTrigger>
            <TabsTrigger value="teams" className="flex items-center gap-2">
              <Users className="w-4 h-4" /> Teams
            </TabsTrigger>
            <TabsTrigger value="programs" className="flex items-center gap-2">
              <Briefcase className="w-4 h-4" /> Programmas
            </TabsTrigger>
            <TabsTrigger value="subprograms" className="flex items-center gap-2">
              <Briefcase className="w-4 h-4" /> Subprogrammas
            </TabsTrigger>
          </TabsList>

          {/* Domains Tab */}
          <TabsContent value="domains">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Building2 className="w-5 h-5 text-blue-700" />
                  Domeinen
                </CardTitle>
                <CardDescription>Beheer de beleidsdomeinen van uw organisatie</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {/* Add new domain form */}
                <div className="flex gap-3 p-4 bg-slate-50 rounded-lg">
                  <Input 
                    placeholder="Naam domein" 
                    value={newDomain.name} 
                    onChange={(e) => setNewDomain({...newDomain, name: e.target.value})}
                    className="flex-1"
                    data-testid="new-domain-name"
                  />
                  <Input 
                    placeholder="Beschrijving (optioneel)" 
                    value={newDomain.description} 
                    onChange={(e) => setNewDomain({...newDomain, description: e.target.value})}
                    className="flex-1"
                  />
                  <Button onClick={handleCreateDomain} disabled={saving || !newDomain.name.trim()} className="bg-blue-900 hover:bg-blue-800">
                    <Plus className="w-4 h-4 mr-2" /> Toevoegen
                  </Button>
                </div>
                
                <Separator />
                
                {/* Domains list */}
                <div className="space-y-2">
                  {domains.map((domain, idx) => (
                    <div key={domain.id} className="flex items-center justify-between p-3 bg-white border rounded-lg hover:bg-slate-50">
                      <div className="flex items-center gap-3">
                        <Badge variant="outline">{idx + 1}</Badge>
                        <div>
                          <div className="font-medium">{domain.name}</div>
                          {domain.description && <div className="text-sm text-slate-500">{domain.description}</div>}
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge className="bg-purple-100 text-purple-800">
                          {policyFields.filter(pf => pf.domain_id === domain.id).length} beleidsvelden
                        </Badge>
                        <Button variant="ghost" size="icon" onClick={() => handleDeleteDomain(domain.id)} className="text-red-500 hover:text-red-700">
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  ))}
                  {domains.length === 0 && (
                    <div className="text-center py-8 text-slate-500">Geen domeinen gevonden. Klik op "Seeddata Laden" om te beginnen.</div>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Policy Fields Tab */}
          <TabsContent value="policyfields">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <FolderTree className="w-5 h-5 text-purple-700" />
                  Beleidsvelden
                </CardTitle>
                <CardDescription>Beheer de beleidsvelden per domein</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {/* Filter & Add form */}
                <div className="flex gap-3 p-4 bg-slate-50 rounded-lg">
                  <Select value={selectedDomainFilter} onValueChange={setSelectedDomainFilter}>
                    <SelectTrigger className="w-48">
                      <SelectValue placeholder="Filter op domein" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">Alle domeinen</SelectItem>
                      {domains.map(d => (
                        <SelectItem key={d.id} value={d.id}>{d.name}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                
                <div className="flex gap-3 p-4 bg-purple-50 rounded-lg">
                  <Select value={newPolicyField.domain_id} onValueChange={(v) => setNewPolicyField({...newPolicyField, domain_id: v})}>
                    <SelectTrigger className="w-48" data-testid="new-policyfield-domain">
                      <SelectValue placeholder="Kies domein" />
                    </SelectTrigger>
                    <SelectContent>
                      {domains.map(d => (
                        <SelectItem key={d.id} value={d.id}>{d.name}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <Input 
                    placeholder="Naam beleidsveld" 
                    value={newPolicyField.name} 
                    onChange={(e) => setNewPolicyField({...newPolicyField, name: e.target.value})}
                    className="flex-1"
                    data-testid="new-policyfield-name"
                  />
                  <Input 
                    placeholder="Beschrijving" 
                    value={newPolicyField.description} 
                    onChange={(e) => setNewPolicyField({...newPolicyField, description: e.target.value})}
                    className="flex-1"
                  />
                  <Button onClick={handleCreatePolicyField} disabled={saving || !newPolicyField.name.trim() || !newPolicyField.domain_id} className="bg-purple-700 hover:bg-purple-600">
                    <Plus className="w-4 h-4 mr-2" /> Toevoegen
                  </Button>
                </div>
                
                <Separator />
                
                {/* Policy fields list */}
                <div className="space-y-2">
                  {filteredPolicyFields.map((pf, idx) => (
                    <div key={pf.id} className="flex items-center justify-between p-3 bg-white border rounded-lg hover:bg-slate-50">
                      <div className="flex items-center gap-3">
                        <Badge variant="outline">{idx + 1}</Badge>
                        <div>
                          <div className="font-medium">{pf.name}</div>
                          <div className="text-sm text-slate-500">Domein: {getDomainName(pf.domain_id)}</div>
                        </div>
                      </div>
                      <Button variant="ghost" size="icon" onClick={() => handleDeletePolicyField(pf.id)} className="text-red-500 hover:text-red-700">
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  ))}
                  {filteredPolicyFields.length === 0 && (
                    <div className="text-center py-8 text-slate-500">Geen beleidsvelden gevonden.</div>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Departments Tab */}
          <TabsContent value="departments">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Users className="w-5 h-5 text-green-700" />
                  Afdelingen
                </CardTitle>
                <CardDescription>Beheer de afdelingen van uw organisatie</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex gap-3 p-4 bg-green-50 rounded-lg">
                  <Input 
                    placeholder="Naam afdeling" 
                    value={newDepartment.name} 
                    onChange={(e) => setNewDepartment({...newDepartment, name: e.target.value})}
                    className="flex-1"
                    data-testid="new-department-name"
                  />
                  <Input 
                    placeholder="Beschrijving" 
                    value={newDepartment.description} 
                    onChange={(e) => setNewDepartment({...newDepartment, description: e.target.value})}
                    className="flex-1"
                  />
                  <Button onClick={handleCreateDepartment} disabled={saving || !newDepartment.name.trim()} className="bg-green-700 hover:bg-green-600">
                    <Plus className="w-4 h-4 mr-2" /> Toevoegen
                  </Button>
                </div>
                
                <Separator />
                
                <div className="space-y-2">
                  {departments.map((dept, idx) => (
                    <div key={dept.id} className="flex items-center justify-between p-3 bg-white border rounded-lg hover:bg-slate-50">
                      <div className="flex items-center gap-3">
                        <Badge variant="outline">{idx + 1}</Badge>
                        <div>
                          <div className="font-medium">{dept.name}</div>
                          {dept.description && <div className="text-sm text-slate-500">{dept.description}</div>}
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge className="bg-teal-100 text-teal-800">
                          {teams.filter(t => t.department_id === dept.id).length} teams
                        </Badge>
                        <Button variant="ghost" size="icon" onClick={() => handleDeleteDepartment(dept.id)} className="text-red-500 hover:text-red-700">
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  ))}
                  {departments.length === 0 && (
                    <div className="text-center py-8 text-slate-500">Geen afdelingen gevonden.</div>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Teams Tab */}
          <TabsContent value="teams">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Users className="w-5 h-5 text-teal-700" />
                  Teams
                </CardTitle>
                <CardDescription>Beheer de teams per afdeling</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex gap-3 p-4 bg-slate-50 rounded-lg">
                  <Select value={selectedDeptFilter} onValueChange={setSelectedDeptFilter}>
                    <SelectTrigger className="w-48">
                      <SelectValue placeholder="Filter op afdeling" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">Alle afdelingen</SelectItem>
                      {departments.map(d => (
                        <SelectItem key={d.id} value={d.id}>{d.name}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                
                <div className="flex gap-3 p-4 bg-teal-50 rounded-lg">
                  <Select value={newTeam.department_id} onValueChange={(v) => setNewTeam({...newTeam, department_id: v})}>
                    <SelectTrigger className="w-48" data-testid="new-team-department">
                      <SelectValue placeholder="Kies afdeling" />
                    </SelectTrigger>
                    <SelectContent>
                      {departments.map(d => (
                        <SelectItem key={d.id} value={d.id}>{d.name}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <Input 
                    placeholder="Naam team" 
                    value={newTeam.name} 
                    onChange={(e) => setNewTeam({...newTeam, name: e.target.value})}
                    className="flex-1"
                    data-testid="new-team-name"
                  />
                  <Button onClick={handleCreateTeam} disabled={saving || !newTeam.name.trim() || !newTeam.department_id} className="bg-teal-700 hover:bg-teal-600">
                    <Plus className="w-4 h-4 mr-2" /> Toevoegen
                  </Button>
                </div>
                
                <Separator />
                
                <div className="space-y-2">
                  {filteredTeams.map((team, idx) => (
                    <div key={team.id} className="flex items-center justify-between p-3 bg-white border rounded-lg hover:bg-slate-50">
                      <div className="flex items-center gap-3">
                        <Badge variant="outline">{idx + 1}</Badge>
                        <div>
                          <div className="font-medium">{team.name}</div>
                          <div className="text-sm text-slate-500">Afdeling: {getDeptName(team.department_id)}</div>
                        </div>
                      </div>
                      <Button variant="ghost" size="icon" onClick={() => handleDeleteTeam(team.id)} className="text-red-500 hover:text-red-700">
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  ))}
                  {filteredTeams.length === 0 && (
                    <div className="text-center py-8 text-slate-500">Geen teams gevonden.</div>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Programs Tab */}
          <TabsContent value="programs">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Briefcase className="w-5 h-5 text-orange-700" />
                  Programmas (P&C)
                </CardTitle>
                <CardDescription>Beheer de P&C programmas van uw organisatie</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex gap-3 p-4 bg-orange-50 rounded-lg">
                  <Input 
                    placeholder="Code (bijv. P01)" 
                    value={newProgram.code} 
                    onChange={(e) => setNewProgram({...newProgram, code: e.target.value})}
                    className="w-32"
                    data-testid="new-program-code"
                  />
                  <Input 
                    placeholder="Naam programma" 
                    value={newProgram.name} 
                    onChange={(e) => setNewProgram({...newProgram, name: e.target.value})}
                    className="flex-1"
                    data-testid="new-program-name"
                  />
                  <Input 
                    placeholder="Beschrijving" 
                    value={newProgram.description} 
                    onChange={(e) => setNewProgram({...newProgram, description: e.target.value})}
                    className="flex-1"
                  />
                  <Button onClick={handleCreateProgram} disabled={saving || !newProgram.name.trim()} className="bg-orange-600 hover:bg-orange-500">
                    <Plus className="w-4 h-4 mr-2" /> Toevoegen
                  </Button>
                </div>
                
                <Separator />
                
                <div className="space-y-2">
                  {programs.map((prog, idx) => (
                    <div key={prog.id} className="flex items-center justify-between p-3 bg-white border rounded-lg hover:bg-slate-50">
                      <div className="flex items-center gap-3">
                        {prog.code && <Badge className="bg-orange-100 text-orange-800">{prog.code}</Badge>}
                        <div>
                          <div className="font-medium">{prog.name}</div>
                          {prog.description && <div className="text-sm text-slate-500">{prog.description}</div>}
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge className="bg-pink-100 text-pink-800">
                          {subPrograms.filter(sp => sp.program_id === prog.id).length} subprogrammas
                        </Badge>
                        <Button variant="ghost" size="icon" onClick={() => handleDeleteProgram(prog.id)} className="text-red-500 hover:text-red-700">
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  ))}
                  {programs.length === 0 && (
                    <div className="text-center py-8 text-slate-500">Geen programmas gevonden.</div>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* SubPrograms Tab */}
          <TabsContent value="subprograms">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Briefcase className="w-5 h-5 text-pink-700" />
                  Subprogrammas
                </CardTitle>
                <CardDescription>Beheer de subprogrammas per programma</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex gap-3 p-4 bg-slate-50 rounded-lg">
                  <Select value={selectedProgFilter} onValueChange={setSelectedProgFilter}>
                    <SelectTrigger className="w-48">
                      <SelectValue placeholder="Filter op programma" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">Alle programmas</SelectItem>
                      {programs.map(p => (
                        <SelectItem key={p.id} value={p.id}>{p.code ? `${p.code}: ` : ''}{p.name}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                
                <div className="flex gap-3 p-4 bg-pink-50 rounded-lg">
                  <Select value={newSubProgram.program_id} onValueChange={(v) => setNewSubProgram({...newSubProgram, program_id: v})}>
                    <SelectTrigger className="w-48" data-testid="new-subprogram-program">
                      <SelectValue placeholder="Kies programma" />
                    </SelectTrigger>
                    <SelectContent>
                      {programs.map(p => (
                        <SelectItem key={p.id} value={p.id}>{p.code ? `${p.code}: ` : ''}{p.name}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <Input 
                    placeholder="Code (bijv. P01.1)" 
                    value={newSubProgram.code} 
                    onChange={(e) => setNewSubProgram({...newSubProgram, code: e.target.value})}
                    className="w-32"
                  />
                  <Input 
                    placeholder="Naam subprogramma" 
                    value={newSubProgram.name} 
                    onChange={(e) => setNewSubProgram({...newSubProgram, name: e.target.value})}
                    className="flex-1"
                    data-testid="new-subprogram-name"
                  />
                  <Button onClick={handleCreateSubProgram} disabled={saving || !newSubProgram.name.trim() || !newSubProgram.program_id} className="bg-pink-600 hover:bg-pink-500">
                    <Plus className="w-4 h-4 mr-2" /> Toevoegen
                  </Button>
                </div>
                
                <Separator />
                
                <div className="space-y-2">
                  {filteredSubPrograms.map((sp, idx) => (
                    <div key={sp.id} className="flex items-center justify-between p-3 bg-white border rounded-lg hover:bg-slate-50">
                      <div className="flex items-center gap-3">
                        {sp.code && <Badge className="bg-pink-100 text-pink-800">{sp.code}</Badge>}
                        <div>
                          <div className="font-medium">{sp.name}</div>
                          <div className="text-sm text-slate-500">Programma: {getProgName(sp.program_id)}</div>
                        </div>
                      </div>
                      <Button variant="ghost" size="icon" onClick={() => handleDeleteSubProgram(sp.id)} className="text-red-500 hover:text-red-700">
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  ))}
                  {filteredSubPrograms.length === 0 && (
                    <div className="text-center py-8 text-slate-500">Geen subprogrammas gevonden.</div>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
