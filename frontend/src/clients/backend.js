/**
 * @fileoverview Client of the backend.
 */

const BASE = '/api/v1';

/** The API rejected a query or did not answer. */
export class ApiError extends Error {
  /**
   * @param {string} code Code of the API, or `unavailable`.
   * @param {?{lat: number, lon: number}=} suggestion Point the person may have meant.
   */
  constructor(code, suggestion = null) {
    super(code);
    this.code = code;
    this.suggestion = suggestion;
  }
}

/** Requests a resource and turns failures into `ApiError`. */
async function request(path, params = {}) {
  let response;
  try {
    response = await fetch(`${BASE}/${path}?${new URLSearchParams(params)}`);
  } catch {
    throw new ApiError('unavailable');
  }
  if (!response.ok) throw new ApiError('unavailable');
  return response.json();
}

/** @return {!Promise<!Object>} Periods, validation results, sources and outline. */
export const fetchMetadata = () => request('metadata');

/** @return {!Promise<!Array<!Object>>} */
export const fetchMunicipalities = () => request('municipalities');

/**
 * @param {{lat: number, lon: number, crop: string}} site
 * @return {!Promise<!Object>} What happened around the site. Fails when the API rejects it.
 */
export async function fetchAssessment({lat, lon, crop}) {
  const body = await request('assessment', {lat, lon, crop});
  if (body.status === 'invalid_site') throw new ApiError(body.code, body.suggestion);
  return body;
}
