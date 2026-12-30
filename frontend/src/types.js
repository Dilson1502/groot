/**
 * @fileoverview Define the types of the data that the API returns and the page
 * handles.
 *
 * There is no code here: `tsc` reads these comments to check every other file.
 */

/** @typedef {'es'|'en'} Language */
/** @typedef {'coffee'|'cocoa'} Crop */
/** @typedef {'old'|'new'} Period */
/** @typedef {'low'|'medium'|'high'} YieldClass */
/** @typedef {'clear'|'slight'|'tied'} Verdict */
/** @typedef {'good'|'fair'|'low'|'insufficient'} Quality */

/**
 * @typedef {'high'|'medium'|'low'|'unsuitable'|'excluded'} SuitabilityClass
 */

/**
 * @typedef {object} Point
 * @property {number} lat Latitude in decimal degrees.
 * @property {number} lon Longitude in decimal degrees.
 */

/**
 * @typedef {object} Place
 * @property {string} name Name of the municipality, in capitals.
 * @property {string} department Name of the department, in capitals.
 */

/**
 * @typedef {object} MunicipalityFacts
 * @property {string} code Official five-digit code.
 * @property {number|null} elevation_m Elevation of the seat.
 * @property {Crop[]} crops Crops with yield records.
 * @property {Partial<Record<Crop, YieldClass>>} zone_classes Class of the zone
 *     around the seat, only of the crops whose zones can be classified.
 */

/** @typedef {Point & Place & MunicipalityFacts} Municipality */

/**
 * @typedef {Place & {code: string, distance_km: number}} NearbyMunicipality
 */

/**
 * @typedef {object} YearRecord
 * @property {number} year Year.
 * @property {number|null} yield_t_ha Yield, or null when it was discarded.
 * @property {number|null} harvested_ha Harvested area.
 * @property {string} flag Whether it was copied, adjusted or discarded.
 */

/**
 * @typedef {object} CropRecord
 * @property {YearRecord[]} history One record per reported year.
 * @property {Quality} quality Reliability of the history.
 * @property {Record<SuitabilityClass, number>|null} suitability_pct Percentage
 *     of the territory in each official class.
 */

/**
 * @typedef {object} PeriodZone
 * @property {YieldClass} yield_class Position among the zones of the country.
 * @property {number} mean_t_ha Mean yield of the neighbors.
 * @property {number} low_t_ha Lower end of the usual range.
 * @property {number} high_t_ha Upper end of the usual range.
 * @property {number} national_t_ha National yield.
 */

/** @typedef {Record<Period, PeriodZone|null> & {all: PeriodZone}} Zone */

/**
 * @typedef {object} ElevationRange
 * @property {number} min_m Lowest elevation.
 * @property {number} max_m Highest elevation.
 */

/**
 * @typedef {object} Warming
 * @property {number} degrees_c Degrees gained in the period.
 * @property {number} equivalent_m Change of elevation that equals them.
 * @property {number} years Length of the period.
 */

/**
 * @typedef {object} YieldForecast
 * @property {number} year Predicted year.
 * @property {number} low_t_ha Lower limit.
 * @property {number} inner_low_t_ha Lower end of the inner band.
 * @property {number} yield_t_ha Central value.
 * @property {number} inner_high_t_ha Upper end of the inner band.
 * @property {number} high_t_ha Upper limit.
 */

/**
 * @typedef {object} AssessmentFacts
 * @property {Crop} crop Crop assessed.
 * @property {NearbyMunicipality} municipality The chosen municipality.
 * @property {NearbyMunicipality} nearest_with_crop Nearest one with the crop.
 * @property {ElevationRange|null} neighbor_elevation Elevation of the
 *     neighbors.
 * @property {number[]|null} monthly_rainfall_mm Mean rainfall of each month.
 * @property {Warming|null} warming Observed warming.
 * @property {CropRecord|null} crop_record What is known of the crop there.
 * @property {YieldForecast[]} forecast Yields predicted there, by year. It is
 *     empty when the last year has no yield.
 */

/**
 * @typedef {AssessmentFacts & {status: 'classified', zone: Zone}}
 *     ClassifiedAssessment
 */

/**
 * @typedef {AssessmentFacts & {status: 'too_far'|'not_supported', zone: null}}
 *     UnclassifiedAssessment
 */

/** @typedef {ClassifiedAssessment|UnclassifiedAssessment} Assessment */

/**
 * @typedef {object} InvalidSite
 * @property {'invalid_site'} status Always the same.
 * @property {string} code Reason of the rejection.
 * @property {Point|null} suggestion Point the person may have meant.
 */

/**
 * @typedef {object} Accuracy
 * @property {number} spearman Rank correlation.
 * @property {number} spearman_ci_low Lower end of its interval.
 * @property {number} spearman_ci_high Upper end of its interval.
 * @property {number} low_tercile Relative yield of the zones marked as low.
 * @property {number} high_tercile Relative yield of the ones marked as high.
 * @property {number} pct_high_correct Percentage of high zones that were so.
 */

/**
 * @typedef {object} Contribution
 * @property {number} r2_without R² without climate.
 * @property {number} r2_with R² with climate.
 * @property {number} ci_low Lower end of the interval of the change.
 * @property {number} ci_high Upper end of the interval of the change.
 */

/**
 * Tell how often the higher central value won, by size of the difference.
 * @typedef {object} ComparisonOdds
 * @property {number} min_gap_pct Lower end of the group: difference between two
 *     central values, as a percentage of their mean.
 * @property {number} win_pct Pairs in which it yielded more, in %.
 * @property {number} tie_pct Pairs that yielded the same, in %.
 * @property {Verdict} verdict How sure the favorite is.
 */

/**
 * Tell what a predicted year can say about two municipalities.
 * @typedef {object} ComparisonTest
 * @property {boolean} favorite_supported Whether a favorite can be named.
 * @property {boolean} floor_supported Whether the higher lower limit tells
 *     which one has less risk.
 * @property {boolean} ceiling_supported Whether the higher upper limit tells
 *     which one has more potential.
 * @property {number} score Points of the higher central value: 100 per win and
 *     50 per tie.
 * @property {number} last_yield_score Points of choosing by the last yield.
 * @property {ComparisonOdds[]} odds Results by size of the difference, from the
 *     smallest.
 */

/**
 * Name the municipality with the best limit of the compared ones.
 * @typedef {{name: string, value: number}} BestLimit
 */

/**
 * Tell what can be said about the compared municipalities in a year.
 * @typedef {object} Outlook
 * @property {{first: string, second: string, isTied: boolean, times: number}|
 *     null} favorite The two with the highest central values, and the times out
 *     of ten that the first one would yield more.
 * @property {BestLimit|null} safest The one with the highest lower limit.
 * @property {BestLimit|null} highest The one with the highest upper limit.
 */

/**
 * @typedef {object} ForecastYear
 * @property {number} year Predicted year.
 * @property {number} tested_years Past years of its test.
 * @property {number} coverage_pct Yields between the limits, in %.
 * @property {number} inner_coverage_pct Yields in the inner band, in %.
 * @property {number} worst_year Year with the fewest between the limits.
 * @property {number} worst_coverage_pct Yields between them then, in %.
 * @property {ComparisonTest|null} comparison Test of the comparison of
 *     municipalities.
 */

/**
 * @typedef {object} ForecastValidation
 * @property {ForecastYear[]} years Test of each predicted year.
 * @property {number} r2_previous_year R² of repeating the previous year.
 * @property {number} r2_model R² of the forecast.
 * @property {number} ci_low Lower end of the interval of the change in R².
 * @property {number} ci_high Upper end of the interval of the change.
 */

/**
 * @typedef {object} CropValidation
 * @property {boolean} zone_supported Whether zones can be classified.
 * @property {boolean} level_supported Whether the exact level is reliable.
 * @property {Accuracy} held_out_municipality Accuracy in unseen municipalities.
 * @property {Contribution} climate_contribution What climate adds.
 * @property {ForecastValidation|null} forecast Test of the forecast.
 */

/**
 * @typedef {object} Source
 * @property {string} id Identifier.
 * @property {string} url Page of the source.
 * @property {string} downloaded_on Date as YYYY-MM-DD.
 */

/**
 * @typedef {object} Metadata
 * @property {Record<Crop, CropValidation>} crops Validation of each crop.
 * @property {number} neighbors Municipalities that define a zone.
 * @property {number} max_distance_km Farthest neighbor that can be classified.
 * @property {number} lapse_rate_c_per_km Degrees lost per kilometer.
 * @property {number} first_climate_year First year with climate.
 * @property {number} first_year First year with yields.
 * @property {number} last_year Last year with yields.
 * @property {number} last_year_old_series Last year of the old series.
 * @property {Source[]} sources External sources.
 * @property {number[][][]} outline Rings of [lon, lat] points.
 */

/**
 * Describe the place in use. The default is the seat of the municipality.
 * @typedef {Point & {elevation: number|null, isPlot: boolean}} Site
 */

/**
 * Identify a municipality of the comparison. The slot is its color, which it
 * keeps when others are removed.
 * @typedef {{code: string, slot: number}} ComparedMunicipality
 */

/** @typedef {'explore'|'compare'|'guide'} Tab */

/**
 * Hold the content of the panel. The summary, if there is one, stays on view
 * under the title while the rest scrolls.
 * @typedef {{title: string, content: Node[], summary?: Node}} SheetContent
 */

/** @typedef {'pesos'|'dollars'} Currency */
/** @typedef {'ton'|'kilo'} PriceUnit */
/** @typedef {'hectares'|'expenses'|'price'} ProfitField */
/** @typedef {'always'|'usually'|'only_high'|'never'} ProfitOutcome */

/**
 * @typedef {object} HarvestCases
 * @property {number} low With the lower limit of the forecast.
 * @property {number} center With its central value.
 * @property {number} high With its upper limit.
 */

/**
 * @typedef {object} ProfitFacts
 * @property {number} returnPct Profit of the central case, in % of the
 *     expenses.
 * @property {number} minimumPerTon Price that recovers the expenses in the
 *     central case.
 * @property {number|null} lowMinimumPerTon The same in the low case, or null
 *     when nothing would be harvested.
 * @property {number} priceMarginPct How far the price is from the minimum, in %
 *     of the price. It is negative when the price is lower.
 */

/** @typedef {HarvestCases & ProfitFacts} Profit */

/**
 * @typedef {object} MoneyDraft
 * @property {number} expenses Expenses of the year, or zero without them.
 * @property {number} pricePerTon Selling price, or zero without it.
 */

/**
 * Hold what the person typed for a crop. Each currency has its own figures,
 * because they are never converted.
 * @typedef {{hectares: number, unit: PriceUnit} & Record<Currency, MoneyDraft>
 *     } ProfitDraft
 */

/**
 * @typedef {object} ProfitDrafts
 * @property {Currency} currency Currency in use.
 * @property {number} pesosPerDollar Exchange rate, or zero without it.
 * @property {Record<Crop, ProfitDraft>} crops Figures of each crop.
 */

/**
 * Write a message in the current language. What is on screen is kept like
 * this, to write it again when the language changes.
 * @typedef {() => string} Message
 */

export {};
