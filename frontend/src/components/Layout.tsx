import {
  Building2,
  Gift,
  GraduationCap,
  Home,
  Menu,
  School,
  ShieldCheck,
  ShoppingBag,
  TicketCheck,
  X,
} from 'lucide-react';

import { useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { useNavigate } from 'react-router-dom';
import { clearSession, readSession } from '../auth/session';

const links = [
  ['/', 'Visão geral', Home],
  ['/alunos', 'Alunos', GraduationCap],
  ['/professores', 'Professores', School],
  ['/empresas', 'Empresas', Building2],
  ['/vantagens', 'Gerenciar vantagens', Gift],
  ['/catalogo', 'Catálogo e resgates', ShoppingBag],
  ['/cupons', 'Conferência de cupons', TicketCheck],
  ['/admin/professores', 'Gestão de professores', ShieldCheck],
  ['/admin/configuracoes', 'Configurações do sistema', ShieldCheck],
] as const;

export function Layout() {
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();
  const session = readSession();
  const allowed = session?.tipo === 'ADMIN' ? new Set(['/','/admin/professores','/admin/configuracoes']) : session?.tipo === 'ALUNO' ? new Set(['/','/alunos','/catalogo']) : session?.tipo === 'PROFESSOR' ? new Set(['/','/alunos','/professores']) : new Set(['/','/empresas','/vantagens','/cupons']);

  return (
    <div className="min-h-screen lg:flex">
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-72 bg-navy text-white transition-transform lg:static lg:translate-x-0 ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-20 items-center justify-between border-b border-white/10 px-6">
          <NavLink
            to="/"
            className="flex items-center gap-3"
            onClick={() => setOpen(false)}
          >
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-mint text-navy">
              <GraduationCap />
            </span>

            <span>
              <b className="block text-lg">Conquista</b>
              <small className="text-blue-200">
                Moeda Estudantil
              </small>
            </span>
          </NavLink>

          <button
            type="button"
            className="lg:hidden"
            onClick={() => setOpen(false)}
            aria-label="Fechar menu"
          >
            <X />
          </button>
        </div>

        <nav
          aria-label="Navegação principal"
          className="space-y-2 p-4"
        >
          {links.filter(([to]) => allowed.has(to)).map(([to, label, Icon]) => {
            const profileLabel = to === '/alunos' && session?.tipo === 'ALUNO' ? 'Meu perfil'
              : to === '/empresas' && session?.tipo === 'EMPRESA' ? 'Meu perfil'
              : to === '/professores' && session?.tipo === 'PROFESSOR' ? 'Meu perfil'
              : label;
            return (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                onClick={() => setOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-4 py-3 font-medium transition ${
                    isActive
                      ? 'bg-white text-navy'
                      : 'text-blue-100 hover:bg-white/10'
                  }`
                }
              >
                <Icon size={19} />
                {profileLabel}
              </NavLink>
            );
          })}
        </nav>

        <div className="absolute bottom-4 left-6 right-6 rounded-2xl bg-white/5 p-3 text-xs text-blue-100">
          <b className="mb-1 block text-white">
            Área autenticada
          </b>
          Acesso restrito conforme seu perfil.
        </div>
      </aside>

      {open && (
        <button
          type="button"
          className="fixed inset-0 z-30 bg-slate-950/40 lg:hidden"
          onClick={() => setOpen(false)}
          aria-label="Fechar menu"
        />
      )}

      <main className="min-w-0 flex-1">
        <header className="flex h-20 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-8">
          <button
            type="button"
            onClick={() => setOpen(true)}
            className="rounded-lg p-2 lg:hidden"
            aria-label="Abrir menu"
          >
            <Menu />
          </button>

          <p className="hidden text-sm text-slate-500 sm:block">
            PUC Minas · Projeto de Software
          </p>

          <span className="rounded-full bg-emerald-50 px-3 py-1.5 text-xs font-bold text-emerald-700">
            Ambiente acadêmico
          </span>
          <button className="btn-secondary ml-3" onClick={() => { clearSession(); navigate('/login', { replace: true }); }}>Sair</button>
        </header>

        <div className="mx-auto max-w-7xl p-4 sm:p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
