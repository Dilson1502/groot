/**
 * @fileoverview Panel over the page for a list, a form or the details of a
 * figure. The browser keeps the keyboard inside and closes it with Escape.
 */

import {messages} from '../i18n/index.js';
import {byId} from './dom.js';

/** @import {SheetContent} from '../types.js' */

/** The only panel of the page. */
export class Sheet {
  /** Finds the panel and connects the ways to close it. */
  constructor() {
    this.dialog_ = /** @type {HTMLDialogElement} */ (byId('sheet'));
    byId('sheet-close').addEventListener('click', () => this.close());
    this.dialog_.addEventListener('click', (event) => {
      // The content fills the panel: the panel itself is only its backdrop.
      if (event.target === this.dialog_) this.close();
    });
  }

  /**
   * Shows something. If the panel is open, replaces what it had.
   * @param {SheetContent} content Title and content.
   * @return {void}
   */
  open({title, content}) {
    byId('sheet-title').textContent = title;
    byId('sheet-close').setAttribute('aria-label', messages.SHEET.close);
    byId('sheet-content').replaceChildren(...content);
    if (!this.dialog_.open) this.dialog_.showModal();
    this.dialog_.scrollTop = 0;
  }

  /**
   * Closes the panel.
   * @return {void}
   */
  close() {
    this.dialog_.close();
  }
}
