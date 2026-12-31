// The cards that take the place of the clock: only one is open. Whoever has one says here how it closes.
import { $ } from './setup.js'

const closers = [
  () => {
    document.body.classList.remove('open', 'clock', 'finishing')
    $('#finish').setAttribute('aria-pressed', false)
  },
]
export const whenCardsClose = (close) => closers.push(close)
export const closeCards = () => closers.forEach((close) => close())
