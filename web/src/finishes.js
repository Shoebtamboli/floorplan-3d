// "Finishes": other fronts and another top for the kitchen, another floor, and the rooms without furniture.
//
// The light maps hold light without colour, so a surface can change its colour and keep its light. The empty flat has
// light of its own (packed.empty): nothing throws the shadow of a sofa that is not there.
import { closeCards } from './cards.js'
import { materialFor, swatchOf } from './materials.js'
import { $, ROOMS, flatGroup, isOn, packed, plan, redrawShadows, state, televisions } from './setup.js'
import { loadLight } from './textures.js'
import { goTo, isFree, me } from './walk.js'

// `now` is the name of the surface as it was built, see materials.js
const CHOICES = [
  { title: 'Kitchen cabinets', now: 'lacq', isKitchen: true, options: { Olive: 'lacq', Oak: 'lacqOak', Ivory: 'lacqIvory' } },
  { title: 'Kitchen counter', now: 'slab', isKitchen: true, options: { 'White marble': 'slab', 'Black granite': 'granite', Travertine: 'counterTrav' } },
  { title: 'Floor', now: 'floor', options: { 'Stone tiles': 'floor', 'Wooden planks': 'wood', 'White marble': 'marble' } },
]
const chosen = Object.fromEntries(CHOICES.map(({ now }) => [now, now]))

const meshes = [] // filled on the first change
const allMeshes = () => {
  if (!meshes.length) flatGroup.traverse((thing) => thing.isMesh && thing.userData.kind && meshes.push(thing))
  return meshes
}
const isKitchen = (room) => plan.types[room] === 'kitchen'

/** Give every surface its material: the chosen one, in the light of the full or the empty flat. */
function dress() {
  for (const mesh of allMeshes()) {
    const { kind, name, room, isLoose } = mesh.userData
    if (kind !== 'room' || isLoose) continue
    const choice = CHOICES.find((one) => one.now === name && (!one.isKitchen || isKitchen(room)))
    mesh.material = materialFor(choice ? chosen[name] : name, room, state.isEmpty ? 'empty' : true)
  }
  state.look = `${Object.values(chosen).join()} ${state.isEmpty}` // the kitchen's steel looks at the room again
  redrawShadows()
}

// ---------------------------------------------------------------- without furniture

export async function setEmpty(empty) {
  if (empty === state.isEmpty) return
  emptyButton.textContent = 'One moment…'
  emptyButton.disabled = true // not twice at a time
  const freeTheOther = await loadLight(empty)
  emptyButton.disabled = false
  state.isEmpty = empty
  for (const mesh of allMeshes()) if (mesh.userData.isLoose) mesh.visible = !empty
  if (empty) for (const screen of Object.values(televisions)) screen.visible = false
  dress()
  freeTheOther()
  if (state.mode === 'walk' && state.room && !isFree(me.x, me.y)) goTo(state.room) // you stood where the sofa is
  showButtons()
}

// ---------------------------------------------------------------- the card

const emptyButton = $('#emptyRooms')
const rows = CHOICES.filter(({ isKitchen: only }) => !only || ROOMS.some(isKitchen)).map((choice) => {
  const { title, now, options } = choice
  const row = document.createElement('div')
  row.className = 'choice'
  row.setAttribute('role', 'radiogroup')
  row.setAttribute('aria-label', title)
  const words = document.createElement('p')
  const name = document.createElement('span')
  words.append(title, name)
  row.append(words)
  const buttons = Object.entries(options).map(([label, look]) => {
    const button = document.createElement('button')
    button.className = 'swatch'
    button.setAttribute('role', 'radio')
    button.setAttribute('aria-label', label)
    button.title = label
    Object.assign(button.style, swatchOf(look))
    button.onclick = () => choose(choice, look)
    row.append(button)
    return { button, look, label }
  })
  $('#choices').append(row)
  return { now, name, buttons }
})

export function choose({ now, isKitchen: only }, look) {
  chosen[now] = look
  dress()
  // you want to see what you change
  const kitchen = state.shownFloor.rooms.find(isKitchen) || ROOMS.find(isKitchen)
  if (only && state.mode === 'walk' && !isKitchen(state.room) && kitchen) {
    goTo(kitchen)
    isOn[kitchen] = true
  }
  if (now === 'floor' && state.mode === 'walk') me.pitch = Math.min(me.pitch, -0.33)
  showButtons()
}

function showButtons() {
  for (const { now, name, buttons } of rows)
    for (const { button, look, label } of buttons) {
      const isIt = chosen[now] === look
      button.setAttribute('aria-checked', isIt)
      if (isIt) name.textContent = label
    }
  emptyButton.textContent = state.isEmpty ? 'Bring the furniture back' : 'Empty the rooms'
  emptyButton.setAttribute('aria-pressed', state.isEmpty)
}

export const isEmptyKnown = Boolean(packed.empty) // a flat from before has no light for it
emptyButton.hidden = !isEmptyKnown
emptyButton.onclick = () => setEmpty(!state.isEmpty)
$('#finish').onclick = () => {
  const isOpen = document.body.classList.contains('finishing')
  closeCards()
  document.body.classList.toggle('finishing', !isOpen)
  $('#finish').setAttribute('aria-pressed', !isOpen)
}
$('#finishes .close').onclick = closeCards
showButtons()
