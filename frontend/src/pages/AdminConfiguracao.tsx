import { useEffect, useState, type FormEvent } from 'react';
import { PageHeader } from '../components/UI';
import { apiMessage } from '../services/api';
import { configuracaoService } from '../services/configuracaoService';
import type { Configuracao } from '../types';

export function AdminConfiguracao() {
  const [config, setConfig] = useState<Configuracao | null>(null);
  const [form, setForm] = useState({ credito_semestral: '1000', validade_cupom_dias: 30, limite_beneficio_percentual: '100' });
  const [notice, setNotice] = useState(''); const [error, setError] = useState('');
  useEffect(() => { configuracaoService.obter().then(item => { setConfig(item); setForm({ credito_semestral: String(item.credito_semestral), validade_cupom_dias: item.validade_cupom_dias, limite_beneficio_percentual: String(item.limite_beneficio_percentual) }); }).catch(e => setError(apiMessage(e))); }, []);
  const save = async (event: React.FormEvent) => { event.preventDefault(); setError(''); setNotice(''); try { const item = await configuracaoService.atualizar(form); setConfig(item); setNotice('Configurações atualizadas.'); } catch (e) { setError(apiMessage(e)); } };
  return <><PageHeader eyebrow="Administração do sistema" title="Configurações globais" description="Uma única fonte de verdade para os parâmetros usados pelos módulos do Conquista." />{(error || notice) && <p role={error ? 'alert' : 'status'} className={`mb-4 rounded-xl p-3 text-sm ${error ? 'bg-rose-50 text-rose-700' : 'bg-emerald-50 text-emerald-800'}`}>{error || notice}</p>}<form className="card max-w-2xl space-y-5 p-6" onSubmit={save}><label className="block"><span className="label">Crédito semestral do professor</span><input className="field" type="number" min="1" step="0.01" value={form.credito_semestral} onChange={e => setForm({ ...form, credito_semestral: e.target.value })} /></label><label className="block"><span className="label">Validade do cupom (dias)</span><input className="field" type="number" min="1" value={form.validade_cupom_dias} onChange={e => setForm({ ...form, validade_cupom_dias: Number(e.target.value) })} /></label><label className="block"><span className="label">Limite geral de benefício (%)</span><input className="field" type="number" min="0" max="100" step="0.01" value={form.limite_beneficio_percentual} onChange={e => setForm({ ...form, limite_beneficio_percentual: e.target.value })} /></label><div className="flex items-center justify-between"><small className="text-slate-500">Versão {config?.versao ?? '—'}</small><button className="btn-primary" type="submit">Salvar configurações</button></div></form></>;
}
