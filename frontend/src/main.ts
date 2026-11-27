import './assets/main.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'
import { installSessionExpiry } from './utils/session'

const app = createApp(App)

app.use(createPinia())
app.use(router)

// Log the user out with a "Session expired" message when their login token expires.
installSessionExpiry(router)

app.mount('#app')
