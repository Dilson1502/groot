/**
 * @fileoverview Open a panel over the page for a list, a form or the details of
 * a figure. The browser keeps the keyboard inside and closes it with Escape.
 */

import {messages} from '../i18n/index.js';
import {findById} from './dom.js';

/** @import {SheetContent} from '../types.js' */

/** Control the only panel of the page. */
export class Sheet {
  /** Find the panel and connect the ways to close it. */
  constructor() {
    this.dialog_ = /** @type {HTMLDialogElement} */ (findById('sheet'));
    findById('sheet-close').addEventListener('click', () => this.close());
    this.dialog_.addEventListener('click', (event) => {
      // Close it only from the backdrop, which is what the content does not
      // fill.
      if (event.target === this.dialog_) this.close();
    });
  }

  /**
   * Show something. If the panel is open, replace what it had.
   * @param {SheetContent} content Title, content and, if there is one, summary.
   * @return {void}
   */
  open({title, content, summary}) {
    findById('sheet-title').textContent = title;
    findById('sheet-close').setAttribute('aria-label', messages.SHEET.close);
    findById('sheet-summary').replaceChildren(...(summary ? [summary] : []));
    findById('sheet-content').replaceChildren(...content);
    if (!this.dialog_.open) this.dialog_.showModal();
    this.dialog_.scrollTop = 0;
  }

  /**
   * Close the panel.
   * @return {void}
   */
  close() {
    this.dialog_.close();
  }
}
