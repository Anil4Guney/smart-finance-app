<template>
  <div class="min-h-screen flex items-center justify-center p-4 sm:p-10 bg-gradient-to-br from-slate-900 via-cyan-800 to-emerald-600">
    <div class="w-full max-w-md rounded-3xl bg-white dark:bg-gray-900 shadow-2xl p-6 sm:p-8">
      <div class="text-center mb-6">
        <img src="/icon.svg" alt="" class="w-14 h-14 rounded-2xl mx-auto mb-3" />
        <h1 class="text-xl font-bold text-gray-900 dark:text-white">Yeni şifre belirle</h1>
      </div>

      <div v-if="done" role="status" class="rounded-2xl border border-emerald-200 dark:border-emerald-500/30 bg-emerald-50 dark:bg-emerald-500/10 px-4 py-3 text-sm text-emerald-900 dark:text-emerald-200">
        <i class="pi pi-check-circle mr-2"></i>Şifren değişti. Güvenlik için tüm cihazlardaki oturumların kapatıldı; yeni şifrenle giriş yapabilirsin.
        <NuxtLink to="/login" class="block mt-3 font-semibold underline">Giriş yap</NuxtLink>
      </div>

      <form v-else @submit.prevent="submit" class="flex flex-col gap-4">
        <div class="flex flex-col gap-2">
          <label for="new-password" class="text-sm font-semibold text-gray-700 dark:text-gray-300">Yeni şifre</label>
          <div class="relative">
            <InputText id="new-password" v-model="password" :type="showPassword ? 'text' : 'password'" autocomplete="new-password" required class="w-full pr-12" />
            <button type="button" class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400" :aria-label="showPassword ? 'Şifreyi gizle' : 'Şifreyi göster'" @click="showPassword = !showPassword">
              <i :class="['pi', showPassword ? 'pi-eye-slash' : 'pi-eye']" />
            </button>
          </div>
          <p class="text-xs text-gray-500 dark:text-gray-400">En az 8 karakter; çok yaygın ya da yalnızca rakamlardan oluşan şifreler kabul edilmez.</p>
        </div>
        <p v-if="error" role="alert" class="text-sm font-medium text-red-600">{{ error }}</p>
        <p v-if="linkBroken" class="text-sm">
          <NuxtLink to="/forgot-password" class="font-semibold text-emerald-600 dark:text-emerald-400 hover:underline">Yeni bir sıfırlama bağlantısı iste</NuxtLink>
        </p>
        <Button type="submit" label="Şifreyi değiştir" :loading="loading" class="w-full" />
      </form>

      <p v-if="!done" class="text-center text-sm text-gray-500 dark:text-gray-400 mt-6">
        <NuxtLink to="/login" class="font-semibold text-emerald-600 dark:text-emerald-400 hover:underline">Girişe dön</NuxtLink>
      </p>
    </div>
  </div>
</template>

<script setup lang="ts">
import InputText from 'primevue/inputtext'
import Button from 'primevue/button'

definePageMeta({ layout: false })

const route = useRoute()
const { AUTH_BASE } = useApiBase()

const password = ref('')
const showPassword = ref(false)
const loading = ref(false)
const done = ref(false)
const error = ref('')
const linkBroken = ref(false)

// Whatever happens next, the token must not stay in the address bar / history
onMounted(() => { history.replaceState(null, '', '/reset-password') })
const uid = String(route.params.uid || '')
const token = String(route.params.token || '')

const submit = async () => {
  error.value = ''
  linkBroken.value = false
  loading.value = true
  try {
    await $fetch(`${AUTH_BASE}/users/reset_password_confirm/`, {
      method: 'POST',
      body: { uid, token, new_password: password.value },
    })
    done.value = true
    password.value = ''
  } catch (e: any) {
    const data = e?.data || {}
    const status = e?.response?.status ?? e?.status
    if (status === 429) {
      error.value = 'Çok fazla deneme yapıldı. Biraz bekleyip tekrar dene.'
    } else if (data.token || data.uid) {
      linkBroken.value = true
      error.value = String((data.token || data.uid)[0])
    } else if (data.new_password) {
      error.value = (data.new_password as string[]).map(translatePasswordMessage).join(' ')
    } else {
      error.value = 'Şifre değiştirilemedi. Lütfen tekrar dene.'
    }
  } finally {
    loading.value = false
  }
}

const PASSWORD_MESSAGES: Record<string, string> = {
  'This password is too common.': 'Bu parola çok geneldir.',
  'This password is entirely numeric.': 'Parola yalnızca rakamlardan oluşamaz.',
}
const translatePasswordMessage = (message: string) =>
  PASSWORD_MESSAGES[message]
  || (/too short/i.test(message) ? 'Parola en az 8 karakter olmalı.' : '')
  || (/too similar/i.test(message) ? 'Parola kullanıcı bilgilerine çok benziyor.' : '')
  || message
</script>
