import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";

import {
  createCustomer,
  getCrmSummary,
  listCustomers,
} from "../api/generated/sdk.gen";
import {
  Card,
  ErrorNote,
  Kpi,
  Nav,
  PageHeader,
  Spinner,
  formatDateTime,
} from "../components/ui";

const Dashboard = () => {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ phone: "", name: "", business_name: "" });

  const summary = useQuery({
    queryKey: ["summary"],
    queryFn: () => getCrmSummary().then((r) => r.data!),
  });

  const customers = useQuery({
    queryKey: ["customers", search],
    queryFn: () =>
      listCustomers({ query: { search: search || undefined, limit: 100 } }).then((r) => r.data!),
  });

  const create = useMutation({
    mutationFn: () =>
      createCustomer({
        body: {
          phone: form.phone,
          name: form.name || undefined,
          business_name: form.business_name || undefined,
        },
      }),
    onSuccess: () => {
      setForm({ phone: "", name: "", business_name: "" });
      setShowForm(false);
      void queryClient.invalidateQueries({ queryKey: ["customers"] });
      void queryClient.invalidateQueries({ queryKey: ["summary"] });
    },
  });

  return (
    <>
      <Nav />
      <main className="mx-auto max-w-6xl px-6 py-8">
        <PageHeader
          title="Clientes"
          subtitle="Quem fala com você no WhatsApp, com o que combinaram e quando."
          action={
            <button
              type="button"
              onClick={() => setShowForm((value) => !value)}
              className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-slate-700"
            >
              {showForm ? "Fechar" : "Novo cliente"}
            </button>
          }
        />

        {showForm ? (
          <Card className="mb-6">
            <form
              className="flex flex-wrap items-end gap-3"
              onSubmit={(event) => {
                event.preventDefault();
                if (form.phone.trim()) create.mutate();
              }}
            >
              <label className="flex flex-col gap-1 text-sm">
                <span className="text-slate-600">Telefone</span>
                <input
                  value={form.phone}
                  onChange={(event) => setForm({ ...form, phone: event.target.value })}
                  placeholder="+5511999990000"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
                  required
                />
              </label>
              <label className="flex flex-col gap-1 text-sm">
                <span className="text-slate-600">Nome</span>
                <input
                  value={form.name}
                  onChange={(event) => setForm({ ...form, name: event.target.value })}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
                />
              </label>
              <label className="flex flex-col gap-1 text-sm">
                <span className="text-slate-600">Negócio</span>
                <input
                  value={form.business_name}
                  onChange={(event) => setForm({ ...form, business_name: event.target.value })}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
                />
              </label>
              <button
                type="submit"
                disabled={create.isPending}
                className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
              >
                {create.isPending ? "Salvando…" : "Salvar"}
              </button>
              {create.isError ? <ErrorNote error={create.error} /> : null}
            </form>
          </Card>
        ) : null}

        <div className="mb-8 grid grid-cols-2 gap-4 lg:grid-cols-4">
          {summary.isLoading ? (
            <Spinner />
          ) : summary.data ? (
            <>
              <Kpi label="Clientes" value={summary.data.customers_total} />
              <Kpi label="Novos (7 dias)" value={summary.data.customers_new_7d} />
              <Kpi label="Lembretes pendentes" value={summary.data.commitments_pending} />
              <Kpi label="Para os próximos 7 dias" value={summary.data.commitments_next_7d} />
            </>
          ) : (
            <ErrorNote error={summary.error} />
          )}
        </div>

        <Card className="p-0">
          <div className="border-b border-slate-200 p-4">
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Buscar por nome, negócio ou telefone…"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
            />
          </div>
          {customers.isLoading ? (
            <Spinner />
          ) : customers.isError ? (
            <ErrorNote error={customers.error} />
          ) : customers.data && customers.data.items.length > 0 ? (
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs tracking-wide text-slate-500 uppercase">
                  <th className="px-4 py-3">Cliente</th>
                  <th className="px-4 py-3">Negócio</th>
                  <th className="px-4 py-3">Telefone</th>
                  <th className="px-4 py-3">Último contato</th>
                </tr>
              </thead>
              <tbody>
                {customers.data.items.map((customer) => (
                  <tr key={customer.id} className="border-t border-slate-100 hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <Link
                        to="/clientes/$id"
                        params={{ id: customer.id }}
                        className="font-medium text-slate-900 hover:underline"
                      >
                        {customer.name ?? "(sem nome)"}
                      </Link>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{customer.business_name ?? "—"}</td>
                    <td className="px-4 py-3 text-slate-600">{customer.phone}</td>
                    <td className="px-4 py-3 text-slate-500">
                      {formatDateTime(customer.last_contact_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p className="p-8 text-center text-sm text-slate-500">
              Nenhum cliente ainda. As conversas do WhatsApp entram aqui automaticamente.
            </p>
          )}
        </Card>
      </main>
    </>
  );
};

export const Route = createFileRoute("/")({
  component: Dashboard,
});
