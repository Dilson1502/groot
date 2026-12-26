/**
 * @fileoverview Client of the backend.
 */

/**
 * @import {
 *   Assessment, Crop, InvalidSite, Metadata, Municipality, Point,
 * } from '../types.js'
 */

const BASE = '/api/v1';

/** The API rejected a query or did not answer. */
export class ApiError extends Error {
  /**
   * Creates the error.
   * @param {string} code Code of the API, or `unavailable`.
   * @param {Point|null} suggestion Point the person may have meant.
   */
  constructor(code, suggestion = null) {
    super(code);
    this.code = code;
    this.suggestion = suggestion;
  }
}

/**
 * Requests a resource and turns failures into `ApiError`.
 * @param {string} path Path of the resource.
 * @param {RequestInit} [options] Options of `fetch`.
 * @return {Promise<any>} Body of the response.
 */
async function request(path, options) {
  let response;
  try {
    response = await fetch(`${BASE}/${path}`, options);
  } catch {
    throw new ApiError('unavailable');
  }
  if (!response.ok) throw new ApiError('unavailable');
  return response.json();
}

/**
 * Requests periods, validation results, sources and outline.
 * @return {Promise<Metadata>} The metadata.
 */
export function fetchMetadata() {
  return request('metadata');
}

/**
 * Requests the municipalities.
 * @return {Promise<Municipality[]>} Every municipality.
 */
export function fetchMunicipalities() {
  return request('municipalities');
}

/**
 * Requests what happened around a site. Fails when the API rejects it.
 * The site goes in the body, because servers log the addresses.
 * @param {Point & {crop: Crop, municipality: string}} site Site, crop and code
 *     of the municipality, which rules even if another seat is nearer.
 * @return {Promise<Assessment>} The assessment.
 */
export async function fetchAssessment({lat, lon, crop, municipality}) {
  /** @type {Assessment|InvalidSite} */
  const body = await request('assessment', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({lat, lon, crop, municipality}),
  });
  if (body.status === 'invalid_site') {
    throw new ApiError(body.code, body.suggestion);
  }
  return body;
}
