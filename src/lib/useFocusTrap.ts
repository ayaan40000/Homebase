import { useEffect, type RefObject } from 'react'

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

/**
 * Modal focus behaviour for aria-modal dialogs: Tab/Shift+Tab cycle
 * inside the container, and focus returns to the element that opened
 * the dialog when it closes. Initial focus and Escape stay with each
 * dialog (they differ per surface).
 */
export function useFocusTrap(active: boolean, containerRef: RefObject<HTMLElement | null>) {
  useEffect(() => {
    if (!active) return
    const previouslyFocused = document.activeElement as HTMLElement | null
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'Tab') return
      const root = containerRef.current
      if (!root) return
      const items = Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE)).filter(
        (el) => el.offsetParent !== null || el === document.activeElement,
      )
      if (items.length === 0) return
      const first = items[0]
      const last = items[items.length - 1]
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault()
        last.focus()
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault()
        first.focus()
      }
    }
    document.addEventListener('keydown', onKey, true)
    return () => {
      document.removeEventListener('keydown', onKey, true)
      // Restore only if focus is still inside the closing dialog (or
      // lost to body); a dialog that already refocused its trigger
      // (filter sheet) must not be overridden.
      const root = containerRef.current
      const current = document.activeElement
      if (
        previouslyFocused &&
        previouslyFocused !== document.body &&
        (current === document.body || (root !== null && root.contains(current)))
      ) {
        previouslyFocused.focus?.()
      }
    }
  }, [active, containerRef])
}
