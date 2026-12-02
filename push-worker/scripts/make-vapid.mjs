// Prints a new VAPID key pair as JSON (used once by the deploy workflow).
import { generateVapidKeys } from '../src/webpush.js';
console.log(JSON.stringify(await generateVapidKeys()));
