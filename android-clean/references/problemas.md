# Problemas de conexión

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `unauthorized` | Falta aceptar el aviso en el teléfono | Desbloquearlo y aceptar "Permitir depuración" |
| No aparece por USB | Cable solo de carga | Probar otro cable o puerto |
| Por WiFi no conecta | Nunca se vinculó | Usar "Vincular dispositivo con código" con esa pantalla abierta |
| El puerto anterior dejó de andar | Cambia al reactivar la depuración inalámbrica | Correr `conectar` de nuevo: lo detecta solo |
| No aparece ningún teléfono | Redes distintas, red de invitados o VPN | Poner los dos en la misma red |
| En macOS no llega a la red | Permiso de red local | Ajustes del Sistema > Privacidad y seguridad > Red local |
| `DELETE_FAILED_DEVICE_POLICY_MANAGER` | La app es administradora del dispositivo | Quitarle ese permiso en Ajustes > Seguridad |

El puerto de vinculación y el de conexión son distintos. Para ver los dos: `adb mdns services`.

La depuración inalámbrica con código requiere Android 11 o posterior.
