<template>
  <div class="max-w-3xl mx-auto">
    <div class="flex items-center gap-3 sm:gap-4 mb-5">
      <div class="bg-emerald-100 dark:bg-emerald-900/40 text-emerald-600 dark:text-emerald-300 p-2.5 sm:p-3 rounded-2xl shadow-sm shrink-0">
        <i class="pi pi-sitemap text-xl sm:text-2xl"></i>
      </div>
      <div>
        <h1 class="text-xl sm:text-3xl font-bold text-gray-900 dark:text-white">Para Akışı</h1>
        <p class="text-xs sm:text-sm text-gray-600 dark:text-gray-400 mt-0.5">Gelirin nereden geldi, nereye gitti.</p>
      </div>
    </div>

    <!-- Ay seçici -->
    <div class="flex items-center justify-between mb-4">
      <button class="w-10 h-10 rounded-full border border-gray-200 dark:border-gray-700 text-gray-600 dark:text-gray-300" aria-label="Önceki ay" @click="shiftMonth(-1)">
        <i class="pi pi-chevron-left"></i>
      </button>
      <span class="font-bold text-lg text-gray-900 dark:text-white">{{ monthTitle }}</span>
      <button class="w-10 h-10 rounded-full border border-gray-200 dark:border-gray-700 text-gray-600 dark:text-gray-300" aria-label="Sonraki ay" @click="shiftMonth(1)">
        <i class="pi pi-chevron-right"></i>
      </button>
    </div>

    <div v-if="loadFailed" role="alert" class="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-200 dark:border-amber-500/30 bg-amber-50 dark:bg-amber-500/10 px-4 py-3 text-sm text-amber-900 dark:text-amber-200">
      <span><i class="pi pi-exclamation-triangle mr-2"></i>Veriler yüklenemedi; tutarlar eksik olabilir.</span>
      <Button label="Tekrar dene" size="small" severity="warn" :loading="status === 'pending'" @click="refresh()" />
    </div>

    <div class="grid grid-cols-3 gap-2 sm:gap-4 mb-5">
      <div class="rounded-2xl bg-white dark:bg-gray-800 border border-gray-100 dark:border-gray-700 p-3 sm:p-4">
        <p class="text-xs text-gray-500 dark:text-gray-400">Gelir</p>
        <p class="font-extrabold text-emerald-600 dark:text-emerald-400 tabular text-sm sm:text-xl">{{ formatCurrency(incomeTotal) }}</p>
      </div>
      <div class="rounded-2xl bg-white dark:bg-gray-800 border border-gray-100 dark:border-gray-700 p-3 sm:p-4">
        <p class="text-xs text-gray-500 dark:text-gray-400">Gider</p>
        <p class="font-extrabold text-rose-600 dark:text-rose-400 tabular text-sm sm:text-xl">{{ formatCurrency(expenseTotal) }}</p>
      </div>
      <div class="rounded-2xl bg-white dark:bg-gray-800 border border-gray-100 dark:border-gray-700 p-3 sm:p-4">
        <p class="text-xs text-gray-500 dark:text-gray-400">Kalan</p>
        <p class="font-extrabold tabular text-sm sm:text-xl" :class="incomeTotal - expenseTotal >= 0 ? 'text-gray-900 dark:text-white' : 'text-rose-600 dark:text-rose-400'">{{ formatCurrency(incomeTotal - expenseTotal) }}</p>
      </div>
    </div>

    <div class="rounded-3xl bg-white dark:bg-gray-800 border border-gray-100 dark:border-gray-700 p-4 sm:p-6 mb-5">
      <div class="flex items-center justify-between mb-3 gap-3">
        <h2 class="font-bold text-gray-900 dark:text-white">Akış</h2>
        <SelectButton v-model="groupBy" :options="groupOptions" optionLabel="label" optionValue="value" :allowEmpty="false" size="small" />
      </div>

      <p v-if="status === 'pending' && !transactions.length" class="py-16 text-center text-sm text-gray-500 dark:text-gray-400">
        <i class="pi pi-spin pi-spinner mr-2"></i>Yükleniyor…
      </p>
      <p v-else-if="!flow.total" class="py-16 text-center text-sm text-gray-500 dark:text-gray-400">
        Bu ay için gelir ya da gider yok.
      </p>

      <svg v-else :viewBox="`0 0 ${flow.width} ${flow.height}`" class="w-full h-auto select-none" role="img"
        :aria-label="`${monthTitle} gelir gider akışı`">
        <g>
          <path v-for="(link, i) in flow.links" :key="i" :d="link.d"
            :fill="link.side === 'in' ? incomeColor(link.index) : outgoColor(link.index)" fill-opacity="0.35" />
        </g>
        <rect :x="flow.centerX" :y="flow.center.y" :width="flow.barWidth" :height="flow.center.h" rx="4" class="fill-gray-800 dark:fill-gray-200" />

        <g v-for="(n, i) in flow.incomes" :key="'in' + n.key">
          <title>{{ n.label }}: {{ formatCurrency(n.amount) }}</title>
          <rect :x="flow.leftX" :y="n.y" :width="flow.barWidth" :height="n.h" rx="4" :fill="incomeColor(i)" />
          <text v-if="n.h >= 14" :x="flow.leftX + flow.barWidth + 6" :y="n.cy - (n.h >= 30 ? 3 : -4)" class="flow-label fill-gray-800 dark:fill-gray-100 stroke-white dark:stroke-gray-800">{{ short(n.label) }}</text>
          <text v-if="n.h >= 30" :x="flow.leftX + flow.barWidth + 6" :y="n.cy + 11" class="flow-label flow-amount fill-gray-600 dark:fill-gray-300 stroke-white dark:stroke-gray-800">{{ formatCurrency(n.amount) }}</text>
        </g>

        <g v-for="(n, i) in flow.outgos" :key="'out' + n.key">
          <title>{{ n.label }}: {{ formatCurrency(n.amount) }}</title>
          <rect :x="flow.rightX" :y="n.y" :width="flow.barWidth" :height="n.h" rx="4" :fill="outgoColor(i)" />
          <text v-if="n.h >= 14" :x="flow.rightX - 6" :y="n.cy - (n.h >= 30 ? 3 : -4)" text-anchor="end" class="flow-label fill-gray-800 dark:fill-gray-100 stroke-white dark:stroke-gray-800">{{ short(n.label) }}</text>
          <text v-if="n.h >= 30" :x="flow.rightX - 6" :y="n.cy + 11" text-anchor="end" class="flow-label flow-amount fill-gray-600 dark:fill-gray-300 stroke-white dark:stroke-gray-800">{{ formatCurrency(n.amount) }}</text>
        </g>
      </svg>
    </div>

    <!-- Bankalara göre -->
    <div class="rounded-3xl bg-white dark:bg-gray-800 border border-gray-100 dark:border-gray-700 p-4 sm:p-6 mb-5">
      <h2 class="font-bold text-gray-900 dark:text-white mb-1">Bankalara göre</h2>
      <p class="text-xs text-gray-500 dark:text-gray-400 mb-4">İşlem ve taksit eklerken seçtiğin banka ya da karta göre bu ayki harcamalar ve devam eden taksitler.</p>

      <p v-if="!bankRows.length" class="text-sm text-gray-500 dark:text-gray-400 py-4">
        Henüz banka bilgisi girilmiş gider ya da taksit yok. İşlem veya taksit eklerken "Banka / kart" alanını doldur.
      </p>
      <ul v-else class="divide-y divide-gray-100 dark:divide-gray-700">
        <li v-for="row in bankRows" :key="row.bank" class="py-3 flex items-start justify-between gap-3">
          <div class="min-w-0">
            <p class="font-semibold text-gray-900 dark:text-white truncate">
              <i class="pi pi-building-columns text-sky-500 mr-1.5 text-sm"></i>{{ row.bank }}
            </p>
            <p v-if="row.plans" class="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
              {{ row.plans }} taksit planı · aylık {{ formatCurrency(row.monthly) }} · toplam kalan {{ formatCurrency(row.remaining) }}
            </p>
          </div>
          <span class="font-bold tabular text-gray-900 dark:text-white shrink-0">{{ formatCurrency(row.spent) }}</span>
        </li>
      </ul>
    </div>
  </div>
</template>

<script setup lang="ts">
definePageMeta({ layout: 'default' })

const { token } = useAuth()
const { API_BASE } = useApiBase()
const { formatCurrency } = useCurrency()
const { subscriptions, loadSubscriptions } = useSubscriptions()

const { data, refresh, status, error } = await useFetch<any[]>(`${API_BASE}/transactions/`, {
  headers: { Authorization: computed(() => `Bearer ${token.value}`) },
})
const transactions = computed(() => (Array.isArray(data.value) ? data.value : []))
const loadFailed = computed(() => status.value !== 'pending' && !!error.value)
onMounted(loadSubscriptions)

// --- Month ---
const now = new Date()
const year = ref(now.getFullYear())
const month = ref(now.getMonth())
const shiftMonth = (delta: number) => {
  const d = new Date(year.value, month.value + delta, 1)
  year.value = d.getFullYear()
  month.value = d.getMonth()
}
const monthTitle = computed(() => formatMonthYearTR(year.value, month.value))
const monthPrefix = computed(() => `${year.value}-${String(month.value + 1).padStart(2, '0')}`)
const monthTx = computed(() => transactions.value.filter(t => String(t.date).startsWith(monthPrefix.value)))

// --- Totals ---
const sum = (type: 'INCOME' | 'EXPENSE') =>
  monthTx.value.filter(t => t.transaction_type === type).reduce((s, t) => s + Number(t.amount), 0)
const incomeTotal = computed(() => sum('INCOME'))
const expenseTotal = computed(() => sum('EXPENSE'))

// --- Flow ---
const groupBy = ref<'category' | 'bank'>('category')
const groupOptions = [
  { label: 'Kategori', value: 'category' },
  { label: 'Banka', value: 'bank' },
]
const NO_BANK = 'Belirtilmemiş'

const group = (type: 'INCOME' | 'EXPENSE', by: 'category' | 'bank') => {
  const map = new Map<string, FlowInput>()
  for (const t of monthTx.value.filter(t => t.transaction_type === type)) {
    const key = by === 'bank' ? (t.bank || NO_BANK) : t.category
    const label = by === 'bank' ? key : categoryLabel(key)
    const entry = map.get(key) || { key, label, amount: 0 }
    entry.amount += Number(t.amount)
    map.set(key, entry)
  }
  return [...map.values()]
}

const flow = computed(() =>
  buildFlow(
    group('INCOME', 'category'),
    group('EXPENSE', groupBy.value),
    { deficitLabel: 'Birikimden', surplusLabel: 'Kalan' },
  ),
)

const INCOME_COLORS = ['#16a34a', '#22c55e', '#4ade80', '#14b8a6', '#2dd4bf', '#84cc16']
const OUTGO_COLORS = ['#ef4444', '#f97316', '#a855f7', '#6366f1', '#eab308', '#3b82f6', '#ec4899', '#14b8a6', '#94a3b8']
const incomeColor = (i: number) => (flow.value.incomes[i]?.key === '__deficit' ? '#94a3b8' : INCOME_COLORS[i % INCOME_COLORS.length])
const outgoColor = (i: number) => (flow.value.outgos[i]?.key === '__surplus' ? '#10b981' : OUTGO_COLORS[i % OUTGO_COLORS.length])
const short = (label: string) => (label.length > 14 ? label.slice(0, 13) + '…' : label)

// --- Per bank: this month's spending + running installment plans ---
const bankRows = computed(() => {
  const rows = new Map<string, { bank: string; spent: number; plans: number; monthly: number; remaining: number }>()
  const row = (bank: string) => {
    if (!rows.has(bank)) rows.set(bank, { bank, spent: 0, plans: 0, monthly: 0, remaining: 0 })
    return rows.get(bank)!
  }
  for (const t of monthTx.value) {
    if (t.transaction_type === 'EXPENSE' && t.bank) row(t.bank).spent += Number(t.amount)
  }
  for (const s of subscriptions.value) {
    if (s.kind === 'INSTALLMENT' && s.isActive && s.bank) {
      const r = row(s.bank)
      r.plans += 1
      r.monthly += s.amount
      r.remaining += s.remainingAmount ?? 0
    }
  }
  return [...rows.values()].sort((a, b) => b.spent + b.monthly - (a.spent + a.monthly))
})
</script>

<style scoped>
.flow-label {
  font-size: 11px;
  font-weight: 600;
  paint-order: stroke;
  stroke-width: 3px;
  stroke-linejoin: round;
}
.flow-amount {
  font-weight: 500;
  font-size: 10px;
}
</style>
