import { api } from './api';
import type { Configuracao } from '../types';
export const configuracaoService = {
  obter: async () => (await api.get<Configuracao>('/admin/configuracoes')).data,
  atualizar: async (data: { credito_semestral: string; validade_cupom_dias: number; limite_beneficio_percentual: string }) => (await api.put<Configuracao>('/admin/configuracoes', data)).data,
};
