const FIRST_NAMES = [
  // Japanese
  'Aiko','Hana','Yuki','Rin','Sakura','Mio','Nana','Sora','Mei','Kana',
  'Haruto','Yuto','Sota','Hiro','Ren','Kaito','Taro','Daiki','Riku','Kenji',
  // Western (female)
  'Emma','Olivia','Sophia','Chloe','Isla','Zoe','Nora','Lily','Mia','Grace',
  // Western (male)
  'Liam','Noah','Ethan','Owen','Lucas','Mason','Caleb','Dylan','Ryan','Jake',
  // South Asian
  'Priya','Ananya','Kavya','Diya','Riya','Shreya','Meera','Nisha','Pooja','Aisha',
  'Arjun','Rohan','Vikram','Kiran','Dev','Rahul','Aditya','Nikhil','Sanjay','Amit',
  // Other / mixed
  'Luna','Nova','Aria','Zara','Lyra','Ember','Iris','Cleo','Sera','Leila',
  'Elian','Kael','Orion','Finn','Theo','Jasper','Miles','Leo','Axel','Rune',
]
const LAST_NAMES = [
  // Japanese
  'Tanaka','Suzuki','Yamamoto','Sato','Watanabe','Ito','Kobayashi','Nakamura',
  'Kimura','Hayashi','Aoki','Inoue','Kato','Fujita','Ogawa','Matsuda','Nishida',
  // Western
  'Smith','Johnson','Williams','Brown','Jones','Garcia','Miller','Davis',
  'Wilson','Moore','Taylor','Anderson','Thomas','Jackson','Harris','Martin',
  'Thompson','White','Lewis','Clark','Walker','Hall','Allen','Young',
  // South Asian
  'Sharma','Patel','Singh','Kumar','Gupta','Mehta','Joshi','Shah',
  'Nair','Reddy','Iyer','Verma','Rao','Bose','Das','Malhotra',
  // Other
  'Cross','Vega','Storm','Vale','Mori','Frost','Ellis','Reed','Cole','Quinn',
]

export function generateName(id) {
  const seed = Number(id) || 0
  const first = FIRST_NAMES[seed % FIRST_NAMES.length]
  const last  = LAST_NAMES[Math.floor(seed / FIRST_NAMES.length) % LAST_NAMES.length]
  return `${first} ${last}`
}

export const ACTIVITY_LABEL = { 1:'Sedentary', 3:'Lightly Active', 5:'Moderately Active', 7:'Active', 10:'Very Athletic' }
export const COMM_LABEL     = { 1:'Very Introverted', 3:'Introverted', 5:'Ambivert', 7:'Extroverted', 10:'Very Extroverted' }
export const GOAL_LABEL     = { 1:'Casual Dating', 2:'Friendship', 3:'Open Relationship', 4:'Long-term', 5:'Marriage' }
export const EDU_LABEL      = { 1:'High School', 2:'Some College', 3:"Bachelor's", 4:"Master's", 5:'Doctorate' }

export function closest(map, val) {
  const keys = Object.keys(map).map(Number)
  const nearest = keys.reduce((a, b) => Math.abs(b - val) < Math.abs(a - val) ? b : a)
  return map[nearest]
}

// ── Avatar fetcher — randomly picks one of 4 styles ──────────────
// Returns { url, name, label }

// 1. Anime — nekos.best
async function _fetchAnime(gender) {
  const endpoint = gender === 'M' ? 'husbando' : 'waifu'
  const res  = await fetch(`https://nekos.best/api/v2/${endpoint}`)
  const json = await res.json()
  const r    = json.results?.[0]
  return {
    url:   r?.url            ?? null,
    name:  r?.character_name ?? 'Unknown',
    label: r?.anime_name     ?? 'Anime',
  }
}

// 2. Real person — randomuser.me
async function _fetchReal(gender) {
  const g   = gender === 'M' ? 'male' : 'female'
  const res  = await fetch(`https://randomuser.me/api/?gender=${g}&inc=picture,name&noinfo`)
  const json = await res.json()
  const r    = json.results?.[0]
  const name = r ? `${r.name.first} ${r.name.last}` : 'Unknown'
  return { url: r?.picture?.large ?? null, name, label: 'Real Person' }
}

// 3. Cartoon — Rick and Morty API (826 characters, all actual show art)
async function _fetchCartoon() {
  const id  = Math.floor(Math.random() * 826) + 1
  const res  = await fetch(`https://rickandmortyapi.com/api/character/${id}`)
  const json = await res.json()
  return {
    url:   json.image ?? null,
    name:  json.name  ?? 'Unknown',
    label: `Rick & Morty · ${json.species ?? 'Character'}`,
  }
}

// 4. Game — League of Legends champion splash art (Data Dragon, no key needed)
const _LOL_CHAMPIONS = [
  'Ahri','Jinx','Lux','Vi','Zed','Yasuo','Thresh','Ezreal','MissFortune',
  'Ashe','Sona','Janna','Kaisa','Seraphine','Akali','Evelynn','Katarina',
  'Irelia','Caitlyn','Orianna','Syndra','Leblanc','Nidalee','Diana','Leona',
  'Morgana','Vayne','Soraka','Nami','Ekko','Jinx','Viego','Yone','Garen',
  'Darius','Teemo','Fizz','Zac','Camille','Fiora','Taliyah','Riven','Xayah',
  'Rakan','Pyke','Neeko','Sylas','Qiyana','Sett','Lillia','Yone','Gwen',
  'Vex','Zeri','Renata','Nilah','KSante','Milio','Naafiri','Briar','Hwei',
]

async function _fetchGame() {
  const champ = _LOL_CHAMPIONS[Math.floor(Math.random() * _LOL_CHAMPIONS.length)]
  // Data Dragon splash art — no API key, always free
  const url = `https://ddragon.leagueoflegends.com/cdn/img/champion/splash/${champ}_0.jpg`
  return { url, name: champ, label: 'League of Legends' }
}

const _SOURCES = [_fetchAnime, _fetchReal, _fetchCartoon, _fetchGame]

export async function fetchAvatar(gender = 'M') {
  const fn = _SOURCES[Math.floor(Math.random() * _SOURCES.length)]
  return fn(gender)
}

// alias so old imports still work
export const fetchAnimeChar = fetchAvatar
