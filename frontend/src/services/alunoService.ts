import { api } from './api';
import type { Aluno, AlunoCreate, AlunoUpdate, ExtratoAluno } from '../types';

export const alunoService = {
  listar: async (busca = '') =>
    (
      await api.get<Aluno[]>('/alunos', {
        params: { busca: busca || undefined },
      })
    ).data,

  obter: async (id: number) =>
    (await api.get<Aluno>(`/alunos/${id}`)).data,

  criar: async (data: AlunoCreate) =>
    (await api.post<Aluno>('/alunos', data)).data,

  atualizar: async (id: number, data: AlunoUpdate) =>
    (await api.put<Aluno>(`/alunos/${id}`, data)).data,

  excluir: async (id: number) => {
    await api.delete(`/alunos/${id}`);
  },

  // Novo: consulta o histórico de moedas do aluno.
  extrato: async (id: number) => {
    const response = (await api.get<ExtratoAluno>(`/alunos/${id}/extrato`)).data;
    return {
      ...response,
      movimentos: response.movimentos.map(item => ({
        ...item,
        // Compatibilidade com resgates criados antes da coluna de estado.
        estado: item.utilizado_em ? 'CONFIRMADO' : (item.estado ?? 'AGUARDANDO_UTILIZACAO'),
      })),
    };
  },
};
