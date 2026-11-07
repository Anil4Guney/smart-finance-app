<script setup lang="ts">
// Free-text bank / card name with suggestions; the user can type any name.
const props = defineProps<{ modelValue: string | null | undefined; inputId?: string }>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()
const listId = `banks-${props.inputId || 'list'}`
</script>

<template>
  <div>
    <InputText
      :id="inputId"
      :modelValue="modelValue || ''"
      @update:modelValue="emit('update:modelValue', String($event ?? ''))"
      :list="listId"
      maxlength="60"
      autocomplete="off"
      placeholder="ör. Garanti, Akbank, Papara"
      class="w-full"
    />
    <datalist :id="listId">
      <option v-for="bank in BANKS" :key="bank" :value="bank" />
    </datalist>
  </div>
</template>
