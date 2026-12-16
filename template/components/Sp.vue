<script setup lang="ts">
/** 띄어쓰기 표시 ␣. <Sp /> 한 칸, <Sp :n="4" /> 네 칸. 글에 ␣ 글자를 직접 적어도 같은 모양으로 나온다. */
withDefaults(defineProps<{ n?: number }>(), { n: 1 })
</script>

<template>
  <span class="sp">{{ '␣'.repeat(n) }}</span>
</template>
