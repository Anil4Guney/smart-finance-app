<template>
  <div class="min-h-screen flex items-center justify-center p-4 sm:p-10 bg-gradient-to-br from-slate-900 via-cyan-800 to-emerald-600">
    <div class="w-full max-w-md rounded-3xl bg-white dark:bg-gray-900 shadow-2xl p-6 sm:p-8">
      <div class="text-center mb-6">
        <img src="/icon.svg" alt="" class="w-14 h-14 rounded-2xl mx-auto mb-3" />
        <h1 class="text-xl font-bold text-gray-900 dark:text-white">Şifreni mi unuttun?</h1>
        <p class="text-sm text-gray-500 dark:text-gray-400 mt-1">Kayıt olurken kullandığın e-posta adresini yaz, sana bir sıfırlama bağlantısı gönderelim.</p>
      </div>

      <div v-if="sent" role="status" class="rounded-2xl border border-emerald-200 dark:border-emerald-500/30 bg-emerald-50 dark:bg-emerald-500/10 px-4 py-3 text-sm text-emerald-900 dark:text-emerald-200">
        <i class="pi pi-check-circle mr-2"></i>Bu adres bir hesaba kayıtlıysa sıfırlama bağlantısı gönderildi. Gelen kutunu ve gereksiz (spam) klasörünü kontrol et.
      </div>

      <form v-else @submit.prevent="submit" class="flex flex-col gap-4">
        <div class="flex flex-col gap-2">
          <label for="reset-email" class="text-sm font-semibold text-gray-700 dark:text-gray-300">E-posta</label>
          <InputText id="reset-email" v-model="email" type="email" autocomplete="email" required class="w-full" />
        </div>
        <p v-if="error" role="alert" class="text-sm font-medium text-red-600">{{ error }}</p>
        <Button type="submit" label="Bağlantı gönder" :loading="loading" class="w-full" />
      </form>

      <p class="text-center text-sm text-gray-500 dark:text-gray-400 mt-6">
        <NuxtLink to="/login" class="font-semibold text-emerald-600 dark:text-emerald-400 hover:underline">Girişe dön</NuxtLink>
      </p>
    </div>
  </div>
</template>

<script setup lang="ts">
import InputText from 'primevue/inputtext'
import Button from 'primevue/button'

definePageMeta({ layout: false })

const { AUTH_BASE } = useApiBase()

const email = ref('')
const loading = ref(false)
const sent = ref(false)
const error = ref('')

const submit = async () => {
  error.value = ''
  loading.value = true
  try {
    await $fetch(`${AUTH_BASE}/users/reset_password/`, { method: 'POST', body: { email: email.value.trim() } })
    sent.value = true
  } catch (e: any) {
    const status = e?.response?.status ?? e?.status
    if (status === 429) error.value = 'Çok fazla istek yapıldı. Biraz bekleyip tekrar dene.'
    else if (status === 503) error.value = 'Şifre sıfırlama şu an kullanılamıyor. Daha sonra tekrar dene.'
    else error.value = translateApiError(e?.data?.email?.[0] || e?.data?.detail, 'İstek gönderilemedi. Lütfen tekrar dene.')
  } finally {
    loading.value = false
  }
}
</script>
