<template>
  <div class="app">
    <router-view />
  </div>
</template>

<style>
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  background: #0f172a;
  color: #f1f5f9;
  font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
  min-height: 100vh;
}

.app {
  min-height: 100vh;
}

h1, h2, h3 {
  color: #f1f5f9;
}

input {
  color: #f1f5f9;
}
</style>
