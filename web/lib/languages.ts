// The languages the agent speaks (Sarvam bulbul:v3), keyed by the code in the agent's
// `language` events and the customer's preferred_language
export const LANGUAGES: { [code: string]: { name: string; native: string } } = {
  'en-IN': { name: 'English', native: 'EN' },
  'hi-IN': { name: 'Hindi', native: 'हिं' },
  'bn-IN': { name: 'Bengali', native: 'বাং' },
  'gu-IN': { name: 'Gujarati', native: 'ગુજ' },
  'kn-IN': { name: 'Kannada', native: 'ಕನ್' },
  'ml-IN': { name: 'Malayalam', native: 'മല' },
  'mr-IN': { name: 'Marathi', native: 'मरा' },
  'od-IN': { name: 'Odia', native: 'ଓଡ଼ି' },
  'pa-IN': { name: 'Punjabi', native: 'ਪੰਜ' },
  'ta-IN': { name: 'Tamil', native: 'தமி' },
  'te-IN': { name: 'Telugu', native: 'తెలు' },
};
