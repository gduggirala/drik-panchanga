#!/usr/bin/env python
# -*- coding: utf-8 -*-

# panchanga.py -- routines for computing tithi, vara, etc.
#
# Copyright (C) 2013 Satish BD
# Downloaded from https://github.com/bdsatish/drik-panchanga
#
# This file is part of the "drik-panchanga" Python library
# for computing Hindu luni-solar calendar based on the Swiss ephemeris
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

"""
Use Swiss ephemeris to calculate tithi, nakshatra, etc.
"""

from __future__ import division
from math import ceil
from collections import namedtuple as struct
from datetime import date as _dt_date
from datetime import datetime as _dt_datetime
from datetime import timedelta as _dt_timedelta
from datetime import timezone as _dt_timezone
import os
import swisseph as swe

# ------- Global options ----------
# Call the corresponding setter functions to modify these
coordinate_flag = swe.FLG_SIDEREAL
nakshatra_system = 'equal'
chosen_ayanamsa = 'Lahiri'
# ---------

Date = struct('Date', ['year', 'month', 'day'])
Place = struct('Place', ['latitude', 'longitude', 'timezone'])

sidereal_year = 365.256360417   # From WolframAlpha

# Hindu sunrise/sunset is calculated w.r.t middle of the sun's disk
# They are geometric, i.e. "true sunrise/set", so refraction is not considered
_sun_rise_flags = swe.BIT_DISC_CENTER + swe.BIT_NO_REFRACTION
_MOON_RISE_FLAGS = {
  'traditional': swe.BIT_DISC_CENTER + swe.BIT_NO_REFRACTION,
  'provider_compatible': swe.BIT_DISC_CENTER,
}
RISE_SET_MODE = 'traditional'

# namah suryaya chandraya mangalaya ... rahuve ketuve namah
swe.RAHU = swe.MEAN_NODE # Rahu = either MEAN_NODE or swe.TRUE_NODE
swe.KETU = swe.PLUTO  # I've mapped Pluto to Ketu
planet_list = [swe.SUN, swe.MOON, swe.MARS, swe.MERCURY, swe.JUPITER,
               swe.VENUS, swe.SATURN, swe.MEAN_NODE, # Rahu = MEAN_NODE
               swe.KETU, swe.URANUS, swe.NEPTUNE ]

def set_rise_set_mode(mode = 'traditional'):
  global RISE_SET_MODE
  normalized = (mode or 'traditional').lower()
  if normalized not in _MOON_RISE_FLAGS:
    normalized = 'traditional'
  RISE_SET_MODE = normalized

def _resolve_rise_set_mode(mode = None):
  normalized = (mode or RISE_SET_MODE or 'traditional').lower()
  if normalized not in _MOON_RISE_FLAGS:
    return 'traditional'
  return normalized

def _moon_rise_flags(mode = None):
  return _MOON_RISE_FLAGS[_resolve_rise_set_mode(mode)]

def set_coordinate_mode(mode = 'sidereal'):
  global coordinate_flag
  if mode.lower() == 'sidereal':
    coordinate_flag = swe.FLG_SIDEREAL
  elif mode.lower() == 'tropical':
    coordinate_flag = swe.FLG_TROPICAL
  else:
    coordinate_flag = swe.FLG_SIDEREAL
    print('Unknown coordinate mode. Assuming sidereal.')

def set_nakshatra_system(system = 'classical'):
  global nakshatra_system
  if system.lower() in ['classical', 'equal']:
    nakshatra_system = 'equal'
  elif system.lower() in ['garga', 'unequal']:
    nakshatra_system = 'unequal'
  else:
    nakshatra_system = 'equal'
    print('Unknown nakshatra system mode. Assuming classical equal spacing.')

def set_chosen_ayanamsa(ayanamsa = 'lahiri'):
  global chosen_ayanamsa
  chosen_ayanamsa = ayanamsa.lower()

def set_ayanamsa_mode():
  ayanamsa = chosen_ayanamsa.lower()
  # Fixed stars...
  if ayanamsa == 'citra':
    swe.set_sid_mode(swe.SIDM_TRUE_CITRA)
  elif ayanamsa == 'revati':
    swe.set_sid_mode(swe.SIDM_TRUE_REVATI)
  elif ayanamsa == 'pushya':
    swe.set_sid_mode(swe.SIDM_TRUE_PUSHYA)
  elif ayanamsa == 'mula':
    swe.set_sid_mode(swe.SIDM_TRUE_MULA)
  elif ayanamsa == 'rohini':
    swe.set_sid_mode(swe.SIDM_USER, 1845436.103611175, 0) # 1845433.3947758612?
  elif ayanamsa == 'rohini_garga':
    # In unequal nakshatra spacing, Rohini spans 20° (b/w 33°20 - 53°20) rather than the usual 13°20
    # So we fix Aldebaran at middle of Rohini, 43°20' instead of 46°40'
    swe.set_sid_mode(swe.SIDM_USER, 1757748.5933482398, 0)
  # Persons who created it...
  elif ayanamsa == 'lahiri':
    swe.set_sid_mode(swe.SIDM_LAHIRI)
  elif ayanamsa == 'krishnamurti':
    swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
  elif ayanamsa == 'raman':
    swe.set_sid_mode(swe.SIDM_RAMAN)
  elif ayanamsa == 'usha_shashi' or ayanamsa == 'ushashashi':
    swe.set_sid_mode(swe.SIDM_USHASHASHI)
  # Research interests...
  elif ayanamsa == 'suryasiddhanta':
    swe.set_sid_mode(swe.SIDM_SURYASIDDHANTA)
  elif ayanamsa == 'revati_359_50':
    swe.set_sid_mode(swe.SIDM_USER, 1926892.343164331, 0)
  elif ayanamsa == 'galc_cent_mid_mula':
    swe.set_sid_mode(swe.SIDM_USER, 1922011.128853056, 0)
  else: # 'default'
    swe.set_sid_mode(swe.SIDM_FAGAN_BRADLEY)

reset_ayanamsa_mode = lambda: swe.set_sid_mode(swe.SIDM_FAGAN_BRADLEY)

# Reference: https://archive.org/details/siddhantaandindiancalenderrobertsewellsankarabalkrishnadikshit1896_200_C/page/21/mode/1up
# Longitudes of ending points of nakshatras according to Garga's unequal spacing
garga_end_points = [ degs + mins / 60 for degs, mins in [
  (0, 0), (13, 20), (20, 0), (33, 20), (53, 20), (66, 40), (73, 20), (93, 20),
  (106, 40), (113, 20), (126, 40), (140, 0), (160, 0), (173, 20), (186, 40),
  (193, 20), (213, 20), (226, 40), (233, 20), (246, 40), (260, 0), (280, 0),
  (293, 20), (306, 40), (312, 20), (326, 40), (346, 40), (360, 0)]]

# Temporary function
def get_planet_name(planet):
  names = { swe.SUN: 'Surya', swe.MOON: 'Candra', swe.KUJA: 'Mangala',
            swe.MERCURY: 'Budha', swe.JUPITER: 'Guru', swe.VENUS: 'Sukra',
            swe.SATURN: 'Sani', swe.RAHU: 'Rahu', swe.KETU: 'Ketu', swe.PLUTO: 'Ketu'}
  return names[planet]

# Convert 23d 30' 30" to 23.508333 degrees
from_dms = lambda degs, mins, secs = 0: degs + mins/60 + secs/3600

# the inverse
def to_dms_prec(deg):
  d = int(deg)
  mins = (deg - d) * 60
  m = int(mins)
  s = round((mins - m) * 60, 6)
  return [d, m, s]

def to_dms(deg):
  d, m, s = to_dms_prec(deg)
  return [d, m, int(s)]

def unwrap_angles(angles):
  """Add 360 to those elements in the input list so that
     all elements are sorted in ascending order."""
  result = angles
  for i in range(1, len(angles)):
    if result[i] < result[i-1]: result[i] += 360

  assert(result == sorted(result))
  return result

# Make angle lie between [-180, 180) instead of [0, 360)
norm180 = lambda angle: (angle - 360) if angle >= 180 else angle;

# Make angle lie between [0, 360)
norm360 = lambda angle: angle % 360

# Ketu is always 180° after Rahu, so same coordinates but different constellations
# i.e if Rahu is in Pisces, Ketu is in Virgo etc
ketu = lambda rahu: (rahu + 180) % 360

# Allow container/runtime environments to override the Swiss Ephemeris data path.
swe.set_ephe_path(os.environ.get('SE_EPHE_PATH', '/usr/share/libswe/ephe'))
init_swisseph = lambda: None

def function(point):
    swe.set_sid_mode(swe.SIDM_USER, point, 0.0)
    #swe.set_sid_mode(swe.SIDM_LAHIRI)
    # Place Revati at 359°50'
    #fval = norm180(swe.fixstar_ut("Revati", point, flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0]) - ((359 + 49/60 + 59/3600) - 360)
    # Place Revati at 0°0'0"
    #fval = norm180(swe.fixstar_ut("Revati", point, flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0])
    # Place Aldebaran in middle of Rohini (Rohini paksha ayanamsha)
    #fval = norm180(swe.fixstar_ut("Aldebaran", point,  swe.FLG_SIDEREAL)[0][0] - (46+40/60))
    # Place Citra at 180°
    fval = swe.fixstar_ut("Citra", point, flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0] - (180)
    # Place Pushya (delta Cancri) at 106°
    # fval = swe.fixstar_ut(",deCnc", point, flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0] - (106)
    return fval

def bisection_search(func, start, stop):
  """Return x ∈ [start, stop] such that func(x) = 0"""
  left = start
  right = stop
  epsilon = 5E-10   # Anything better than this puts the loop below infinite

  while True:
    middle = (left + right) / 2
    midval =  func(middle)
    rtval = func(right)
    if midval * rtval >= 0:
      right = middle
    else:
      left = middle

    if (right - left) <= epsilon: break

  found = (right + left) / 2
  fval = func(found)
  if round(fval, 6) != 0: # expected func(x) = 0 for converged solution
    print(f"{func.__name__}({found}) = {fval} != 0")
    print(f"WARNING: convergence likely failed; answer is unreliable.")

  return found

def inverse_lagrange(x, y, ya):
  """Given two lists x and y, find the value of x = xa when y = ya, i.e., f(xa) = ya"""
  assert(len(x) == len(y))
  total = 0
  for i in range(len(x)):
    numer = 1
    denom = 1
    for j in range(len(x)):
      if j != i:
        numer *= (ya - y[j])
        denom *= (y[i] - y[j])

    total += numer * x[i] / denom

  return total

# Julian Day number as on (year, month, day) at 00:00 UTC
gregorian_to_jd = lambda date, hours = 0.0: swe.julday(date.year, date.month, date.day, hours)
jd_to_gregorian = lambda jd: swe.revjul(jd, swe.GREG_CAL)   # returns (y, m, d, h, min, s)

def local_time_to_jdut1(year, month, day, hour = 0, minutes = 0, seconds = 0, timezone = 0.0):
  """Converts local time to JD(UT1)"""
  y, m, d, h, mnt, s = swe.utc_time_zone(year, month, day, hour, minutes, seconds, timezone)
  # BUG in pyswisseph: replace 0 by s
  jd_et, jd_ut1 = swe.utc_to_jd(y, m, d, h, mnt, 0, cal = swe.GREG_CAL)
  return jd_ut1

def nakshatra_end_point(nakshatra_number):
  """Given nakshatra_number [1..27] return the longitude at which it ends"""
  if nakshatra_system == 'unequal':
    return garga_end_points[nakshatra_number]
  else:
    return nakshatra_number * 360 / 27

def nakshatra_pada(longitude):
  """Gives nakshatra (1..27) and paada (1..4) in which given longitude lies"""
  if nakshatra_system == 'unequal':
    return nakshatra_pada_unequal_system(longitude)
  else:
    return nakshatra_pada_equal_spacing(longitude)

def nakshatra_pada_equal_spacing(longitude):
  # Traditional - equal division of ecliptic into 27 parts -
  # 27 nakshatras span 360°
  one_star = (360 / 27)  # = 13°20'
  # Each nakshatra has 4 padas, so 27 x 4 = 108 padas in 360°
  one_pada = (360 / 108) # = 3°20'
  quotient = int(longitude / one_star)
  reminder = (longitude - quotient * one_star)
  pada = int(reminder / one_pada)
  # convert 0..26 to 1..27 and 0..3 to 1..4
  return [1 + quotient, 1 + pada]

# This is more closer to observed phenomena than equal division
def nakshatra_pada_unequal_system(longitude):
  """Gives nakshatra (1..27) and paada (1..4) which given longitude lies, according to Garga system"""
  assert(longitude > 0)
  assert(longitude < 360)

  end_points = garga_end_points
  # Linear search
  for nak in range(len(end_points)):
    if longitude < end_points[nak]: break

  # there are 4 padas in between two nakshatras
  one_pada = (end_points[nak] - end_points[nak - 1]) / 4

  for pada in [1, 2, 3, 4]:
    if longitude < end_points[nak - 1] + pada * one_pada: break

  # nak is 1..27 and pada is 1..4
  return [nak, pada]

def planet_longitude(jd, planet):
  """Computes nirayana (sidereal) or sayana (tropical) longitude of given planet on jd"""
  set_ayanamsa_mode()
  longi = swe.calc_ut(jd, planet, flags = swe.FLG_SWIEPH | coordinate_flag)
  reset_ayanamsa_mode()
  return norm360(longi[0][0]) # degrees

solar_longitude = lambda jd: planet_longitude(jd, swe.SUN)
lunar_longitude = lambda jd: planet_longitude(jd, swe.MOON)

def sunrise(jd, place):
  """Sunrise when centre of disc is at horizon for given date and place"""
  lat, lon, tz = place
  result = swe.rise_trans(jd - tz/24, swe.SUN, geopos = (lon, lat, 0), rsmi = _sun_rise_flags + swe.CALC_RISE)
  rise = result[1][0]  # julian-day number
  # Convert to local time
  return [rise + tz/24., to_dms((rise - jd) * 24 + tz)]

# def sunset(jd, place):
#   """Sunset when centre of disc is at horizon for given date and place"""
#   lat, lon, tz = place
#   result = swe.rise_trans(jd - tz/24, swe.SUN, lon, lat, rsmi=swe.BIT_DISC_CENTER + swe.CALC_SET)
#   setting = result[1][0]  # julian-day number
#   # Convert to local time
#   return [setting + tz/24., to_dms((setting - jd) * 24 + tz)]

def sunset(jd, place):
  """Sunset when centre of disc is at horizon for given date and place"""
  lat, lon, tz = place
  result = swe.rise_trans(jd - tz/24, swe.SUN, geopos = (lon, lat, 0), rsmi = _sun_rise_flags + swe.CALC_SET)
  setting = result[1][0]  # julian-day number
  # Convert to local time
  return [setting + tz/24., to_dms((setting - jd) * 24 + tz)]

# def moonrise(jd, place):
#   """Moonrise when centre of disc is at horizon for given date and place"""
#   lat, lon, tz = place
#   result = swe.rise_trans(jd - tz/24, swe.MOON, lon, lat, rsmi=swe.BIT_DISC_CENTER + swe.CALC_RISE)
#   rise = result[1][0]  # julian-day number
#   # Convert to local time
#   return to_dms((rise - jd) * 24 + tz)

def moonrise(jd, place, mode = None):
  """Moonrise when centre of disc is at horizon for given date and place"""
  lat, lon, tz = place
  result = swe.rise_trans(jd - tz/24, swe.MOON, geopos = (lon, lat, 0), rsmi = _moon_rise_flags(mode) + swe.CALC_RISE)
  rise = result[1][0]  # julian-day number
  rise_local_jd = rise + tz / 24.0
  # If transit falls outside this civil day, there is no moonrise for this date.
  if rise_local_jd < jd or rise_local_jd >= jd + 1.0:
    return None
  # Convert to local time
  return to_dms((rise - jd) * 24 + tz)

# def moonset(jd, place):
#   """Moonset when centre of disc is at horizon for given date and place"""
#   lat, lon, tz = place
#   result = swe.rise_trans(jd - tz/24, swe.MOON, lon, lat, rsmi=swe.BIT_DISC_CENTER + swe.CALC_SET)
#   setting = result[1][0]  # julian-day number
#   # Convert to local time
#   return to_dms((setting - jd) * 24 + tz)

def moonset(jd, place, mode = None):
  """Moonset when centre of disc is at horizon for given date and place"""
  lat, lon, tz = place
  result = swe.rise_trans(jd - tz/24, swe.MOON, geopos = (lon, lat, 0), rsmi = _moon_rise_flags(mode) + swe.CALC_SET)
  setting = result[1][0]  # julian-day number
  setting_local_jd = setting + tz / 24.0
  # If transit falls outside this civil day, there is no moonset for this date.
  if setting_local_jd < jd or setting_local_jd >= jd + 1.0:
    return None
  # Convert to local time
  return to_dms((setting - jd) * 24 + tz)

# Tithi doesn't depend on Ayanamsa
def tithi(jd, place):
  """Tithi at sunrise for given date and place. Also returns tithi's end time."""
  tz = place.timezone
  # 1. Find time of sunrise
  rise = sunrise(jd, place)[0] - tz / 24

  # 2. Find tithi at this JDN
  moon_phase = lunar_phase(rise)
  today = ceil(moon_phase / 12)
  degrees_left = today * 12 - moon_phase

  # 3. Compute longitudinal differences at intervals of 0.25 days from sunrise
  offsets = [0.25, 0.5, 0.75, 1.0]
  lunar_long_diff = [ (lunar_longitude(rise + t) - lunar_longitude(rise)) % 360 for t in offsets ]
  solar_long_diff = [ (solar_longitude(rise + t) - solar_longitude(rise)) % 360 for t in offsets ]
  relative_motion = [ moon - sun for (moon, sun) in zip(lunar_long_diff, solar_long_diff) ]

  # 4. Find end time by 4-point inverse Lagrange interpolation
  y = relative_motion
  x = offsets
  # compute fraction of day (after sunrise) needed to traverse 'degrees_left'
  approx_end = inverse_lagrange(x, y, degrees_left)
  ends = (rise + approx_end - jd) * 24 + tz
  answer = [int(today), to_dms(ends)]

  # 5. Check for skipped tithi
  moon_phase_tmrw = lunar_phase(rise + 1)
  tomorrow = ceil(moon_phase_tmrw / 12)
  isSkipped = (tomorrow - today) % 30 > 1
  if isSkipped:
    # interpolate again with same (x,y)
    leap_tithi = today + 1
    degrees_left = leap_tithi * 12 - moon_phase
    approx_end = inverse_lagrange(x, y, degrees_left)
    ends = (rise + approx_end -jd) * 24 + place.timezone
    leap_tithi = 1 if today == 30 else leap_tithi
    answer += [int(leap_tithi), to_dms(ends)]

  return answer


def nakshatra(jd, place):
  """Current nakshatra as of julian day (jd)
     1 = Asvini, 2 = Bharani, ..., 27 = Revati
  """
  # 1. Find time of sunrise
  lat, lon, tz = place
  rise = sunrise(jd, place)[0] - tz / 24.  # Sunrise at UT 00:00

  offsets = [0.0, 0.25, 0.5, 0.75, 1.0]
  longitudes = [ lunar_longitude(rise + t) for t in offsets]

  # 2. Today's nakshatra is when offset = 0
  # There are 27 Nakshatras spanning 360 degrees
  nak = nakshatra_pada(longitudes[0])[0]  # ignore pada

  # 3. Find end time by 5-point inverse Lagrange interpolation
  y = unwrap_angles(longitudes)
  x = offsets
  approx_end = inverse_lagrange(x, y, nakshatra_end_point(nak))
  ends = (rise - jd + approx_end) * 24 + tz
  answer = [int(nak), to_dms(ends)]

  # 4. Check for skipped nakshatra
  nak_tmrw = nakshatra_pada(longitudes[-1])[0]  # ignore pada
  isSkipped = (nak_tmrw - nak) % 27 > 1
  if isSkipped:
    leap_nak = nak + 1
    approx_end = inverse_lagrange(offsets, longitudes, nakshatra_end_point(leap_nak))
    ends = (rise - jd + approx_end) * 24 + tz
    leap_nak = 1 if nak == 27 else leap_nak
    answer += [int(leap_nak), to_dms(ends)]

  return answer


def yoga(jd, place):
  """Yoga at given jd and place.
     1 = Vishkambha, 2 = Priti, ..., 27 = Vaidhrti
  """
  # 1. Find time of sunrise
  lat, lon, tz = place
  rise = sunrise(jd, place)[0] - tz / 24.  # Sunrise at UT 00:00

  # 2. Find the Nirayana longitudes and add them
  lunar_long = lunar_longitude(rise)
  solar_long = solar_longitude(rise)
  total = (lunar_long + solar_long) % 360
  # There are 27 Yogas spanning 360 degrees
  yog = ceil(total * 27 / 360)

  # 3. Find how many longitudes is there left to be swept
  degrees_left = yog * (360 / 27) - total

  # 3. Compute longitudinal sums at intervals of 0.25 days from sunrise
  offsets = [0.25, 0.5, 0.75, 1.0]
  lunar_long_diff = [ (lunar_longitude(rise + t) - lunar_longitude(rise)) % 360 for t in offsets ]
  solar_long_diff = [ (solar_longitude(rise + t) - solar_longitude(rise)) % 360 for t in offsets ]
  total_motion = [ moon + sun for (moon, sun) in zip(lunar_long_diff, solar_long_diff) ]

  # 4. Find end time by 4-point inverse Lagrange interpolation
  y = total_motion
  x = offsets
  # compute fraction of day (after sunrise) needed to traverse 'degrees_left'
  approx_end = inverse_lagrange(x, y, degrees_left)
  ends = (rise + approx_end - jd) * 24 + tz
  answer = [int(yog), to_dms(ends)]

  # 5. Check for skipped yoga
  lunar_long_tmrw = lunar_longitude(rise + 1)
  solar_long_tmrw = solar_longitude(rise + 1)
  total_tmrw = (lunar_long_tmrw + solar_long_tmrw) % 360
  tomorrow = ceil(total_tmrw * 27 / 360)
  isSkipped = (tomorrow - yog) % 27 > 1
  if isSkipped:
    # interpolate again with same (x,y)
    leap_yog = yog + 1
    degrees_left = leap_yog * (360 / 27) - total
    approx_end = inverse_lagrange(x, y, degrees_left)
    ends = (rise + approx_end - jd) * 24 + tz
    leap_yog = 1 if yog == 27 else leap_yog
    answer += [int(leap_yog), to_dms(ends)]

  return answer


def karana(jd, place):
  """Returns the karana and their ending times. (from 1 to 60)"""
  tz = place.timezone
  # 1. Find time of sunrise
  rise = sunrise(jd, place)[0]

  # 2. Find karana at this JDN
  moon_phase = lunar_phase(rise)
  today = ceil(moon_phase / 6)
  degrees_left = today * 6 - moon_phase

  # 3. Compute longitudinal differences at intervals of 0.25 days from sunrise
  offsets = [0.25, 0.5, 0.75, 1.0]
  lunar_long_diff = [ (lunar_longitude(rise + t) - lunar_longitude(rise)) % 360 for t in offsets ]
  solar_long_diff = [ (solar_longitude(rise + t) - solar_longitude(rise)) % 360 for t in offsets ]
  relative_motion = [ moon - sun for (moon, sun) in zip(lunar_long_diff, solar_long_diff) ]

  # 4. Find end time by 4-point inverse Lagrange interpolation
  y = relative_motion
  x = offsets
  # compute fraction of day (after sunrise) needed to traverse 'degrees_left'
  approx_end = inverse_lagrange(x, y, degrees_left)
  ends = (rise + approx_end - jd) * 24 + tz
  answer = [int(today), to_dms(ends)]

  return answer

def _karana_number_for_phase(moon_phase):
  karana_number = int(ceil(moon_phase / 6.0))
  if karana_number <= 0:
    return 60
  if karana_number > 60:
    return ((karana_number - 1) % 60) + 1
  return karana_number

def _karana_index_at_ut(jd_ut):
  return _karana_number_for_phase(lunar_phase(jd_ut))

def _bisect_karana_transition_ut(start_ut, end_ut, active_karana, iterations = 50):
  left = start_ut
  right = end_ut
  for _ in range(iterations):
    middle = (left + right) / 2.0
    if _karana_index_at_ut(middle) == active_karana:
      left = middle
    else:
      right = middle
  return right

def karana_transitions(jd, place, window_start = None, window_end = None, search_padding_days = 1.0):
  """Returns ordered karana transition boundaries as [karana_number, end_jd_local]."""
  tz = place.timezone
  if window_start is None:
    window_start = jd
  if window_end is None:
    window_end = jd + 1.0

  start_ut = window_start - tz / 24.0 - search_padding_days
  end_ut = window_end - tz / 24.0 + search_padding_days
  step = 1.0 / 24.0
  epsilon = 1e-7

  transitions = []
  cursor_ut = start_ut
  active_karana = _karana_index_at_ut(cursor_ut)

  while cursor_ut < end_ut:
    next_ut = min(cursor_ut + step, end_ut)
    next_karana = _karana_index_at_ut(next_ut)

    guard = 0
    while next_karana != active_karana and guard < 6:
      transition_ut = _bisect_karana_transition_ut(cursor_ut, next_ut, active_karana)
      transition_local = transition_ut + tz / 24.0
      transitions.append([int(active_karana), transition_local])

      cursor_ut = transition_ut + epsilon
      active_karana = _karana_index_at_ut(cursor_ut)
      next_karana = _karana_index_at_ut(next_ut)
      guard += 1

    cursor_ut = next_ut
    active_karana = next_karana

  unique = {}
  for karana_num, transition_local in transitions:
    key = round(transition_local, 12)
    unique[key] = [int(karana_num), transition_local]
  return [unique[key] for key in sorted(unique)]

def vaara(jd):
  """Weekday for given Julian day. 0 = Sunday, 1 = Monday,..., 6 = Saturday"""
  return int(ceil(jd + 1) % 7)

def masa(jd, place, amanta = True):
  """Returns lunar month and if it is adhika or not.
     Set amanta = False for Purnimanta month.
     1 = Chaitra, 2 = Vaisakha, ..., 12 = Phalguna"""
  ti = tithi(jd, place)[0]
  critical = sunrise(jd, place)[0]  # - tz/24 ?
  last_moon = new_moon(critical, ti, -1) if amanta else full_moon(critical, ti, -1)
  next_moon = new_moon(critical, ti, +1) if amanta else full_moon(critical, ti, +1)
  this_solar_month = raasi(last_moon)
  next_solar_month = raasi(next_moon)
  is_leap_month = (this_solar_month == next_solar_month)
  if amanta:
    maasa = this_solar_month + 1
  else:
    maasa = 1 if (this_solar_month == 10 and ti >= 15) else this_solar_month + 2
  if maasa > 12: maasa = (maasa % 12)
  return [int(maasa), is_leap_month]

# epoch-midnight to given midnight
# Days elapsed since beginning of Kali Yuga
ahargana = lambda jd: jd - 588465.5

def elapsed_year(jd, maasa_num):
  ahar = ahargana(jd)  # or (jd + sunrise(jd, place)[0])
  kali = int((ahar + (4 - maasa_num) * 30) / sidereal_year)
  saka = kali - 3179
  vikrama = saka + 135
  return kali, saka

# New moon day: sun and moon have same longitude (0 degrees = 360 degrees difference)
def new_moon(jd, tithi_, opt = -1):
  """Returns JDN, where
     opt = -1:  JDN < jd such that lunar_phase(JDN) = 360 degrees
     opt = +1:  JDN >= jd such that lunar_phase(JDN) = 360 degrees
  """
  if opt == -1:  start = jd - tithi_         # previous new moon
  if opt == +1:  start = jd + (30 - tithi_)  # next new moon
  # Search within a span of (start +- 2) days
  x = [ -2 + offset/4 for offset in range(17) ]
  y = [lunar_phase(start + i) for i in x]
  y = unwrap_angles(y)
  y0 = inverse_lagrange(x, y, 360)
  return start + y0

# assumes "tithi" 1..30 are from new moon to new moon
# so tithi = 15 is full moon day
# Full moon day: sun and moon are 180 deg apart
def full_moon(jd, tithi_, opt = -1):
  """Returns JDN, where
     opt = -1:  JDN < jd such that lunar_phase(JDN) = 180 degrees
     opt = +1:  JDN >= jd such that lunar_phase(JDN) = 180 degrees
  """
  if opt == -1:    # previous full moon
    start = jd - (tithi_ - 15) if tithi_ > 15 else jd - (tithi_ + 15)
  if opt == +1:   # next full moon
    start = jd + (15 - tithi_) if tithi_ < 15 else jd - tithi_ + 45
  # Search within a span of (start +- 2) days
  x = [ -2 + offset/4 for offset in range(17) ]
  y = [lunar_phase(start + i) for i in x]
  y = unwrap_angles(y)
  y0 = inverse_lagrange(x, y, 180)
  return start + y0

def raasi(jd):
  """Zodiac of given jd. 1 = Mesha, ... 12 = Meena"""
  s = solar_longitude(jd)
  solar_nirayana = solar_longitude(jd)
  # 12 rasis occupy 360 degrees, so each one is 30 degrees
  return ceil(solar_nirayana / 30.)

def lunar_phase(jd):
  solar_long = solar_longitude(jd)
  lunar_long = lunar_longitude(jd)
  moon_phase = (lunar_long - solar_long) % 360
  return moon_phase

_TITHI_NAMES_EN = {
  1: "Prathama",
  2: "Dwitiya",
  3: "Tritiya",
  4: "Chaturthi",
  5: "Panchami",
  6: "Shashthi",
  7: "Saptami",
  8: "Ashtami",
  9: "Navami",
  10: "Dashami",
  11: "Ekadashi",
  12: "Dwadashi",
  13: "Trayodashi",
  14: "Chaturdashi",
  15: "Purnima",
  16: "Prathama",
  17: "Dwitiya",
  18: "Tritiya",
  19: "Chaturthi",
  20: "Panchami",
  21: "Shashthi",
  22: "Saptami",
  23: "Ashtami",
  24: "Navami",
  25: "Dashami",
  26: "Ekadashi",
  27: "Dwadashi",
  28: "Trayodashi",
  29: "Chaturdashi",
  30: "Amavasya",
}

_NAKSHATRA_NAMES_EN = {
  1: "Ashwini",
  2: "Bharani",
  3: "Krittika",
  4: "Rohini",
  5: "Mrigashirsha",
  6: "Ardra",
  7: "Punarvasu",
  8: "Pushya",
  9: "Ashlesha",
  10: "Magha",
  11: "Purva Phalguni",
  12: "Uttara Phalguni",
  13: "Hasta",
  14: "Chitra",
  15: "Swati",
  16: "Vishakha",
  17: "Anuradha",
  18: "Jyeshtha",
  19: "Moola",
  20: "Purva Ashadha",
  21: "Uttara Ashadha",
  22: "Shravana",
  23: "Dhanishtha",
  24: "Shatabhisha",
  25: "Purva Bhadrapada",
  26: "Uttara Bhadrapada",
  27: "Revati",
}

_MASA_NAMES_EN = {
  1: "Chaitra",
  2: "Vaishakha",
  3: "Jyeshtha",
  4: "Ashadha",
  5: "Shravana",
  6: "Bhadrapada",
  7: "Ashwin",
  8: "Kartika",
  9: "Margashirsha",
  10: "Pausha",
  11: "Magha",
  12: "Phalguna",
}

def _fixed_offset_timezone(offset_hours):
  whole_seconds = int(round(float(offset_hours) * 3600))
  return _dt_timezone(_dt_timedelta(seconds = whole_seconds))

def _datetime_to_jd_utc(dt):
  utc_dt = dt.astimezone(_dt_timezone.utc)
  hours = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0 + utc_dt.microsecond / 3600000000.0
  return swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, hours)

def _jd_utc_to_datetime(jd):
  year, month, day, hours = jd_to_gregorian(jd)
  return _dt_datetime(year, month, day, tzinfo = _dt_timezone.utc) + _dt_timedelta(hours = hours)

def _local_jd_to_datetime(local_jd, tz_offset_hours):
  year, month, day, hours = jd_to_gregorian(local_jd)
  return _dt_datetime(year, month, day, tzinfo = _fixed_offset_timezone(tz_offset_hours)) + _dt_timedelta(hours = hours)

def _local_jd_to_iso(local_jd, tz_offset_hours):
  return _local_jd_to_datetime(local_jd, tz_offset_hours).isoformat(timespec = "seconds")

def jd_to_local_iso(jd, tz_offset_hours):
  """Convert an absolute UTC Julian Day to ISO local time using a fixed offset."""
  return _jd_utc_to_datetime(jd).astimezone(_fixed_offset_timezone(tz_offset_hours)).isoformat(timespec = "seconds")

def parse_iso_datetime_to_jd(dt_iso, fallback_tz_offset_hours = None):
  """Parse an ISO datetime and return absolute UTC Julian Day.

  If dt_iso is timezone-naive, fallback_tz_offset_hours must be provided.
  """
  if not isinstance(dt_iso, str) or not dt_iso:
    raise ValueError("Invalid ISO datetime")

  try:
    parsed = _dt_datetime.fromisoformat(dt_iso.replace("Z", "+00:00"))
  except ValueError as exc:
    raise ValueError("Invalid ISO datetime") from exc

  if parsed.tzinfo is None:
    if fallback_tz_offset_hours is None:
      raise ValueError("Timezone-naive datetime requires fallback_tz_offset_hours")
    parsed = parsed.replace(tzinfo = _fixed_offset_timezone(fallback_tz_offset_hours))

  return _datetime_to_jd_utc(parsed)

def _local_date_from_jd_utc(jd, tz_offset_hours):
  local_jd = jd + float(tz_offset_hours) / 24.0
  year, month, day, _ = jd_to_gregorian(local_jd)
  return _dt_date(year, month, day)

def _civil_date_to_jd(civil_date):
  if isinstance(civil_date, str):
    civil_date = _dt_date.fromisoformat(civil_date)
  return gregorian_to_jd(Date(civil_date.year, civil_date.month, civil_date.day))

def _paksha_from_tithi_num(tithi_num):
  return "Shukla" if 1 <= int(tithi_num) <= 15 else "Krishna"

def _tithi_in_paksha(tithi_num):
  return ((int(tithi_num) - 1) % 15) + 1

def _tithi_name(tithi_num):
  tithi_num = int(tithi_num)
  return "%s %s" % (_paksha_from_tithi_num(tithi_num), _TITHI_NAMES_EN[tithi_num])

def _tithi_number_for_phase(moon_phase):
  tithi_num = int(ceil(moon_phase / 12.0))
  if tithi_num <= 0:
    return 30
  if tithi_num > 30:
    return ((tithi_num - 1) % 30) + 1
  return tithi_num

def _tithi_number_at_ut(jd_ut):
  return _tithi_number_for_phase(lunar_phase(jd_ut))

def _nakshatra_number_at_ut(jd_ut):
  return int(nakshatra_pada(lunar_longitude(jd_ut))[0])

def _bisect_index_transition_ut(start_ut, end_ut, active_index, index_func, iterations = 50):
  left = start_ut
  right = end_ut
  for _ in range(iterations):
    middle = (left + right) / 2.0
    if index_func(middle) == active_index:
      left = middle
    else:
      right = middle
  return right

def _next_index_transition_ut(jd_ut, index_func, step_days = 1.0 / 24.0, max_days = 3.0):
  active_index = index_func(jd_ut)
  cursor = jd_ut
  end = jd_ut + max_days
  while cursor < end:
    next_cursor = min(cursor + step_days, end)
    next_index = index_func(next_cursor)
    if next_index != active_index:
      return _bisect_index_transition_ut(cursor, next_cursor, active_index, index_func)
    cursor = next_cursor
  return None

def get_tithi_at_time(jd, place):
  """Return tithi details at an exact absolute UTC Julian Day."""
  tithi_num = _tithi_number_at_ut(jd)
  ends_at_jd = _next_index_transition_ut(jd, _tithi_number_at_ut)
  return {
    "tithi_number": int(tithi_num),
    "tithi_name": _tithi_name(tithi_num),
    "paksha": _paksha_from_tithi_num(tithi_num),
    "tithi_in_paksha": _tithi_in_paksha(tithi_num),
    "ends_at_jd": ends_at_jd,
  }

def get_nakshatra_at_time(jd, place):
  """Return nakshatra details at an exact absolute UTC Julian Day."""
  nak_num = _nakshatra_number_at_ut(jd)
  ends_at_jd = _next_index_transition_ut(jd, _nakshatra_number_at_ut)
  return {
    "nakshatra_number": int(nak_num),
    "nakshatra_name": _NAKSHATRA_NAMES_EN.get(int(nak_num), str(nak_num)),
    "ends_at_jd": ends_at_jd,
  }

def get_masa_at_time(jd, place, amanta = True):
  """Return lunar month details at an exact absolute UTC Julian Day."""
  ti = _tithi_number_at_ut(jd)
  last_moon = new_moon(jd, ti, -1) if amanta else full_moon(jd, ti, -1)
  next_moon = new_moon(jd, ti, +1) if amanta else full_moon(jd, ti, +1)
  this_solar_month = raasi(last_moon)
  next_solar_month = raasi(next_moon)
  is_leap_month = (this_solar_month == next_solar_month)
  if amanta:
    maasa = this_solar_month + 1
  else:
    maasa = 1 if (this_solar_month == 10 and ti >= 15) else this_solar_month + 2
  if maasa > 12:
    maasa = (maasa % 12)
  return {
    "masa_number": int(maasa),
    "masa_name": _MASA_NAMES_EN.get(int(maasa), str(maasa)),
    "masa_type": "adhika" if is_leap_month else "normal",
    "is_adhika_masa": bool(is_leap_month),
  }

def get_aparahna(jd, place):
  """Return the Aparahna window for the local civil date represented by jd.

  The jd argument follows the existing panchanga civil-day convention: it is
  the Julian Day for the requested local civil date at 00:00.
  """
  sunrise_jd = sunrise(jd, place)[0]
  sunset_jd = sunset(jd, place)[0]
  day_duration = sunset_jd - sunrise_jd
  return {
    "sunrise_jd": sunrise_jd,
    "sunset_jd": sunset_jd,
    "aparahna_start_jd": sunrise_jd + day_duration * 3.0 / 5.0,
    "aparahna_end_jd": sunrise_jd + day_duration * 4.0 / 5.0,
  }

def interval_overlap_minutes(start_a, end_a, start_b, end_b):
  """Return overlap duration in minutes between two JD intervals."""
  overlap_start = max(float(start_a), float(start_b))
  overlap_end = min(float(end_a), float(end_b))
  if overlap_end <= overlap_start:
    return 0.0
  return (overlap_end - overlap_start) * 24.0 * 60.0

def _tithi_transition_events_for_window(window_start_jd, window_end_jd, place, search_padding_days = 3.0):
  tz = place.timezone
  start_ut = window_start_jd - tz / 24.0 - search_padding_days
  end_ut = window_end_jd - tz / 24.0 + search_padding_days
  step = 1.0 / 24.0
  epsilon = 1e-7

  transitions = []
  cursor_ut = start_ut
  active_tithi = _tithi_number_at_ut(cursor_ut)

  while cursor_ut < end_ut:
    next_ut = min(cursor_ut + step, end_ut)
    next_tithi = _tithi_number_at_ut(next_ut)

    guard = 0
    while next_tithi != active_tithi and guard < 6:
      transition_ut = _bisect_index_transition_ut(cursor_ut, next_ut, active_tithi, _tithi_number_at_ut)
      transition_local = transition_ut + tz / 24.0
      transitions.append([int(active_tithi), transition_local])

      cursor_ut = transition_ut + epsilon
      active_tithi = _tithi_number_at_ut(cursor_ut)
      next_tithi = _tithi_number_at_ut(next_ut)
      guard += 1

    cursor_ut = next_ut
    active_tithi = next_tithi

  unique = {}
  for tithi_num, transition_local in transitions:
    key = round(transition_local, 12)
    unique[key] = [int(tithi_num), transition_local]
  return [unique[key] for key in sorted(unique)]

def find_tithi_intervals_for_date(civil_date, place):
  """Return tithi intervals overlapping the requested local civil date."""
  if isinstance(civil_date, str):
    civil_date = _dt_date.fromisoformat(civil_date)
  window_start = _civil_date_to_jd(civil_date)
  window_end = window_start + 1.0
  events = _tithi_transition_events_for_window(window_start, window_end, place)

  intervals = []
  for index in range(1, len(events)):
    start_jd = float(events[index - 1][1])
    end_jd = float(events[index][1])
    if end_jd <= start_jd:
      continue
    if end_jd <= window_start or start_jd >= window_end:
      continue
    tithi_num = int(events[index][0])
    intervals.append({
      "tithi_number": tithi_num,
      "tithi_name": _tithi_name(tithi_num),
      "paksha": _paksha_from_tithi_num(tithi_num),
      "tithi_in_paksha": _tithi_in_paksha(tithi_num),
      "start_jd": start_jd,
      "end_jd": end_jd,
    })
  return intervals

def _calendar_is_amanta(calendar_system):
  return (calendar_system or "amanta").lower() != "purnimanta"

def _place_payload(place):
  return {
    "lat": float(place.latitude),
    "lon": float(place.longitude),
    "tz_offset_hours": float(place.timezone),
  }

def _reference_payload(event_datetime, event_place, calendar_system):
  jd_ut = parse_iso_datetime_to_jd(event_datetime, event_place.timezone)
  tithi_info = get_tithi_at_time(jd_ut, event_place)
  masa_info = get_masa_at_time(jd_ut, event_place, amanta = _calendar_is_amanta(calendar_system))
  reference = {}
  reference.update(tithi_info)
  reference.update(masa_info)
  reference["event_jd"] = jd_ut
  reference["event_local_date"] = _local_date_from_jd_utc(jd_ut, event_place.timezone).isoformat()
  return reference

def _observance_day_masa(civil_date, place, calendar_system):
  jd = _civil_date_to_jd(civil_date)
  aparahna = get_aparahna(jd, place)
  midpoint_local = (aparahna["aparahna_start_jd"] + aparahna["aparahna_end_jd"]) / 2.0
  return get_masa_at_time(midpoint_local - place.timezone / 24.0, place, amanta = _calendar_is_amanta(calendar_system))

def _masa_matches(candidate_masa, reference, adhika_masa_rule, allow_adhika_fallback = False):
  if candidate_masa["masa_number"] != reference["masa_number"]:
    return False

  event_type = reference.get("masa_type", "normal")
  candidate_type = candidate_masa.get("masa_type", "normal")

  if adhika_masa_rule == "tradition_specific":
    return True

  if event_type == "adhika":
    return candidate_type == "adhika" or allow_adhika_fallback

  if adhika_masa_rule in ("bypass_adhika_for_normal_death", "match_adhika_if_event_adhika"):
    return candidate_type != "adhika"

  return candidate_type != "adhika"

def _aparahna_tithi_candidate(civil_date, place, target_tithi_number, calendar_system = "amanta", reference = None, adhika_masa_rule = "bypass_adhika_for_normal_death", allow_adhika_fallback = False):
  jd = _civil_date_to_jd(civil_date)
  aparahna = get_aparahna(jd, place)
  candidate_masa = _observance_day_masa(civil_date, place, calendar_system)

  if reference is not None and not _masa_matches(candidate_masa, reference, adhika_masa_rule, allow_adhika_fallback):
    return None

  intervals = [
    interval
    for interval in find_tithi_intervals_for_date(civil_date, place)
    if int(interval["tithi_number"]) == int(target_tithi_number)
  ]
  if not intervals:
    return None

  best = None
  for interval in intervals:
    overlap_minutes = interval_overlap_minutes(
      interval["start_jd"],
      interval["end_jd"],
      aparahna["aparahna_start_jd"],
      aparahna["aparahna_end_jd"],
    )
    fallback_minutes = interval_overlap_minutes(
      interval["start_jd"],
      interval["end_jd"],
      jd,
      aparahna["sunset_jd"],
    )
    score = overlap_minutes if overlap_minutes > 0 else fallback_minutes
    if score <= 0:
      continue

    candidate = {
      "date": civil_date.isoformat(),
      "rule": "aparahna_tithi_overlap" if overlap_minutes > 0 else "greatest_tithi_interval_before_sunset",
      "sunrise_jd": aparahna["sunrise_jd"],
      "sunset_jd": aparahna["sunset_jd"],
      "aparahna_start_jd": aparahna["aparahna_start_jd"],
      "aparahna_end_jd": aparahna["aparahna_end_jd"],
      "tithi_overlap_start_jd": max(interval["start_jd"], aparahna["aparahna_start_jd"]) if overlap_minutes > 0 else max(interval["start_jd"], jd),
      "tithi_overlap_end_jd": min(interval["end_jd"], aparahna["aparahna_end_jd"]) if overlap_minutes > 0 else min(interval["end_jd"], aparahna["sunset_jd"]),
      "tithi_interval_start_jd": interval["start_jd"],
      "tithi_interval_end_jd": interval["end_jd"],
      "overlap_minutes": overlap_minutes,
      "fallback_overlap_minutes": fallback_minutes,
      "tithi": {
        "tithi_number": int(interval["tithi_number"]),
        "tithi_name": interval["tithi_name"],
        "paksha": interval["paksha"],
        "tithi_in_paksha": int(interval["tithi_in_paksha"]),
      },
      "masa": candidate_masa,
      "requires_pandit_confirmation": overlap_minutes <= 0 or adhika_masa_rule == "tradition_specific" or (allow_adhika_fallback and reference and reference.get("masa_type") == "adhika" and candidate_masa.get("masa_type") != "adhika"),
      "warnings": [],
    }
    if overlap_minutes <= 0:
      candidate["warnings"].append("Target tithi did not overlap Aparahna; selected greatest interval before sunset.")
    if adhika_masa_rule == "tradition_specific":
      candidate["warnings"].append("Adhika masa rule is tradition-specific and requires Pandit confirmation.")
    if allow_adhika_fallback and reference and reference.get("masa_type") == "adhika" and candidate_masa.get("masa_type") != "adhika":
      candidate["warnings"].append("Reference death occurred in Adhika Masa, but this match is not in Adhika Masa.")

    if best is None:
      best = candidate
    else:
      best_score = best["overlap_minutes"] if best["overlap_minutes"] > 0 else best["fallback_overlap_minutes"]
      if score > best_score:
        best = candidate

  return best

def _format_aparahna_result(candidate, tz_offset_hours):
  result = dict(candidate)
  for key in [
    "sunrise_jd",
    "sunset_jd",
    "aparahna_start_jd",
    "aparahna_end_jd",
    "tithi_overlap_start_jd",
    "tithi_overlap_end_jd",
    "tithi_interval_start_jd",
    "tithi_interval_end_jd",
  ]:
    result.pop(key, None)
  result["sunrise"] = _local_jd_to_iso(candidate["sunrise_jd"], tz_offset_hours)
  result["sunset"] = _local_jd_to_iso(candidate["sunset_jd"], tz_offset_hours)
  result["aparahna_start"] = _local_jd_to_iso(candidate["aparahna_start_jd"], tz_offset_hours)
  result["aparahna_end"] = _local_jd_to_iso(candidate["aparahna_end_jd"], tz_offset_hours)
  result["tithi_overlap_start"] = _local_jd_to_iso(candidate["tithi_overlap_start_jd"], tz_offset_hours)
  result["tithi_overlap_end"] = _local_jd_to_iso(candidate["tithi_overlap_end_jd"], tz_offset_hours)
  result["tithi_interval_start"] = _local_jd_to_iso(candidate["tithi_interval_start_jd"], tz_offset_hours)
  result["tithi_interval_end"] = _local_jd_to_iso(candidate["tithi_interval_end_jd"], tz_offset_hours)
  result["overlap_minutes"] = round(float(candidate["overlap_minutes"]), 2)
  if "fallback_overlap_minutes" in result:
    result["fallback_overlap_minutes"] = round(float(result["fallback_overlap_minutes"]), 2)
  return result

def find_aparahna_tithi_match(target_tithi_number, from_date, place, direction = "forward", max_search_days = 400, calendar_system = "amanta", reference = None, adhika_masa_rule = "bypass_adhika_for_normal_death", allow_adhika_fallback = False):
  """Find the next date where target tithi overlaps Aparahna at place."""
  if isinstance(from_date, str):
    from_date = _dt_date.fromisoformat(from_date)
  step = 1 if direction == "forward" else -1
  cursor = from_date

  for _ in range(max_search_days):
    cursor = cursor + _dt_timedelta(days = step)
    candidate = _aparahna_tithi_candidate(cursor, place, target_tithi_number, calendar_system, reference, adhika_masa_rule, allow_adhika_fallback)
    if not candidate:
      continue

    run = [candidate]
    lookahead = cursor
    for _ in range(2):
      lookahead = lookahead + _dt_timedelta(days = step)
      next_candidate = _aparahna_tithi_candidate(lookahead, place, target_tithi_number, calendar_system, reference, adhika_masa_rule, allow_adhika_fallback)
      if not next_candidate:
        break
      run.append(next_candidate)

    valid_run = [item for item in run if item["overlap_minutes"] > 0]
    selectable_run = valid_run or run
    # TODO: Requires Pandit confirmation for specific tradition tie-breakers.
    chosen = max(selectable_run, key = lambda item: item["overlap_minutes"] if item["overlap_minutes"] > 0 else item["fallback_overlap_minutes"])
    if len(run) > 1:
      chosen = dict(chosen)
      chosen["candidate_dates"] = [
        {
          "date": item["date"],
          "overlap_minutes": round(float(item["overlap_minutes"]), 2),
          "fallback_overlap_minutes": round(float(item["fallback_overlap_minutes"]), 2),
          "rule": item["rule"],
        }
        for item in sorted(run, key = lambda item: item["date"])
      ]
      chosen["selection_reason"] = "Selected greater Aparahna vyapti." if valid_run else "Selected greatest target tithi interval before sunset."
    return chosen

  raise ValueError("Could not find matching Aparahna tithi within search window")

def _normalize_reference_for_response(reference, include_nakshatra = None):
  normalized = {
    "tithi_number": reference["tithi_number"],
    "tithi_name": reference["tithi_name"],
    "paksha": reference["paksha"],
    "tithi_in_paksha": reference["tithi_in_paksha"],
    "masa_number": reference["masa_number"],
    "masa_name": reference["masa_name"],
    "masa_type": reference["masa_type"],
    "event_local_date": reference.get("event_local_date"),
  }
  if include_nakshatra:
    normalized.update(include_nakshatra)
  return normalized

def calculate_next_maasikam(
  death_datetime,
  event_place,
  performance_place,
  search_from_date = None,
  count = 1,
  direction = "forward",
  calendar_system = "amanta",
  adhika_masa_rule = "bypass_adhika_for_normal_death",
):
  reference = _reference_payload(death_datetime, event_place, calendar_system)
  if search_from_date is None:
    search_from_date = _dt_date.fromisoformat(reference["event_local_date"]) + _dt_timedelta(days = 20)
  elif isinstance(search_from_date, str):
    search_from_date = _dt_date.fromisoformat(search_from_date)

  results = []
  cursor = search_from_date
  for _ in range(int(count)):
    match = find_aparahna_tithi_match(
      reference["tithi_number"],
      cursor,
      performance_place,
      direction = direction,
      max_search_days = 400,
      calendar_system = calendar_system,
      reference = None,
      adhika_masa_rule = adhika_masa_rule,
    )
    results.append(_format_aparahna_result(match, performance_place.timezone))
    cursor = _dt_date.fromisoformat(match["date"])

  return {
    "event": "maasikam",
    "input": {
      "death_datetime": death_datetime,
      "event_location": _place_payload(event_place),
      "performance_location": _place_payload(performance_place),
      "search_from_date": search_from_date.isoformat(),
      "count": int(count),
      "direction": direction,
      "calendar_system": calendar_system,
      "adhika_masa_rule": adhika_masa_rule,
    },
    "reference": _normalize_reference_for_response(reference),
    "results": results,
    "requires_pandit_confirmation": any(item.get("requires_pandit_confirmation") for item in results),
    "warnings": sorted({warning for item in results for warning in item.get("warnings", [])}),
  }

def calculate_next_samvatsareekam(
  death_datetime,
  event_place,
  performance_place,
  target_year = None,
  search_from_date = None,
  direction = "forward",
  calendar_system = "amanta",
  adhika_masa_rule = "bypass_adhika_for_normal_death",
):
  reference = _reference_payload(death_datetime, event_place, calendar_system)
  event_date = _dt_date.fromisoformat(reference["event_local_date"])

  if target_year is not None:
    if direction == "forward":
      cursor = _dt_date(int(target_year), 1, 1) - _dt_timedelta(days = 1)
    else:
      cursor = _dt_date(int(target_year), 12, 31) + _dt_timedelta(days = 1)
    max_days = 370
  elif search_from_date is not None:
    cursor = _dt_date.fromisoformat(search_from_date) if isinstance(search_from_date, str) else search_from_date
    max_days = 800
  else:
    cursor = event_date + _dt_timedelta(days = 299 if direction == "forward" else -299)
    max_days = 800

  try:
    match = find_aparahna_tithi_match(
      reference["tithi_number"],
      cursor,
      performance_place,
      direction = direction,
      max_search_days = max_days,
      calendar_system = calendar_system,
      reference = reference,
      adhika_masa_rule = adhika_masa_rule,
    )
  except ValueError:
    if reference.get("masa_type") != "adhika":
      raise
    match = find_aparahna_tithi_match(
      reference["tithi_number"],
      cursor,
      performance_place,
      direction = direction,
      max_search_days = max_days,
      calendar_system = calendar_system,
      reference = reference,
      adhika_masa_rule = adhika_masa_rule,
      allow_adhika_fallback = True,
    )

  observance = _format_aparahna_result(match, performance_place.timezone)
  observance["rule"] = "same_masa_same_tithi_aparahna" if observance["overlap_minutes"] > 0 else observance["rule"]
  observance["reason"] = "Reference tithi overlaps Aparahna kala on this civil date at performance location."

  return {
    "event": "samvatsareekam",
    "input": {
      "death_datetime": death_datetime,
      "event_location": _place_payload(event_place),
      "performance_location": _place_payload(performance_place),
      "target_year": target_year,
      "search_from_date": cursor.isoformat(),
      "direction": direction,
      "calendar_system": calendar_system,
      "adhika_masa_rule": adhika_masa_rule,
    },
    "reference": _normalize_reference_for_response(reference),
    "observance": observance,
    "requires_pandit_confirmation": bool(observance.get("requires_pandit_confirmation")),
    "warnings": observance.get("warnings", []),
  }

def _sunrise_jd_for_date(civil_date, place):
  return sunrise(_civil_date_to_jd(civil_date), place)[0]

def _sunrise_match_detail(civil_date, place, mode):
  sunrise_local = _sunrise_jd_for_date(civil_date, place)
  sunrise_ut = sunrise_local - place.timezone / 24.0
  if mode == "tithi":
    detail = get_tithi_at_time(sunrise_ut, place)
    match_number = detail["tithi_number"]
    match_name = detail["tithi_name"]
  else:
    detail = get_nakshatra_at_time(sunrise_ut, place)
    match_number = detail["nakshatra_number"]
    match_name = detail["nakshatra_name"]
  return sunrise_local, sunrise_ut, detail, match_number, match_name

def _find_sunrise_observance(target_number, kind, from_date, place, direction = "forward", max_search_days = 500, duplicate_sunrise_rule = "first"):
  if isinstance(from_date, str):
    from_date = _dt_date.fromisoformat(from_date)
  step = 1 if direction == "forward" else -1
  cursor = from_date

  for _ in range(max_search_days):
    cursor = cursor + _dt_timedelta(days = step)
    sunrise_local, sunrise_ut, detail, match_number, match_name = _sunrise_match_detail(cursor, place, kind)
    if int(match_number) != int(target_number):
      continue

    candidates = [{
      "date": cursor.isoformat(),
      "sunrise_jd": sunrise_local,
      "sunrise_ut_jd": sunrise_ut,
      "matched_number": int(match_number),
      "matched_name": match_name,
      "detail": detail,
    }]
    next_date = cursor + _dt_timedelta(days = step)
    next_sunrise_local, next_sunrise_ut, next_detail, next_number, next_name = _sunrise_match_detail(next_date, place, kind)
    if int(next_number) == int(target_number):
      candidates.append({
        "date": next_date.isoformat(),
        "sunrise_jd": next_sunrise_local,
        "sunrise_ut_jd": next_sunrise_ut,
        "matched_number": int(next_number),
        "matched_name": next_name,
        "detail": next_detail,
      })

    ordered = sorted(candidates, key = lambda item: item["date"])
    if duplicate_sunrise_rule == "second" and len(ordered) > 1:
      chosen = ordered[1]
    elif duplicate_sunrise_rule == "maximum_duration" and len(ordered) > 1:
      chosen = max(ordered, key = lambda item: (item["detail"].get("ends_at_jd") or item["sunrise_ut_jd"]) - item["sunrise_ut_jd"])
    else:
      chosen = ordered[0]

    result = {
      "date": chosen["date"],
      "rule": "%s_at_sunrise" % kind,
      "sunrise": _local_jd_to_iso(chosen["sunrise_jd"], place.timezone),
      "matched_%s" % kind: chosen["matched_name"],
      "matched_number": chosen["matched_number"],
      "requires_pandit_confirmation": duplicate_sunrise_rule not in ("first", "second", "maximum_duration"),
      "warnings": [],
    }
    if len(ordered) > 1:
      result["duplicate_sunrise_candidates"] = [
        {
          "date": item["date"],
          "sunrise": _local_jd_to_iso(item["sunrise_jd"], place.timezone),
          "matched_%s" % kind: item["matched_name"],
        }
        for item in ordered
      ]
      result["selection_reason"] = "Selected first sunrise date by default." if duplicate_sunrise_rule == "first" else "Selected by duplicate_sunrise_rule=%s." % duplicate_sunrise_rule
    return result

  raise ValueError("Could not find matching %s at sunrise within search window" % kind)

def calculate_next_janmadinam(
  birth_datetime,
  event_place,
  performance_place,
  target_year = None,
  search_from_date = None,
  mode = "nakshatra",
  calendar_system = "amanta",
  duplicate_sunrise_rule = "first",
):
  jd_ut = parse_iso_datetime_to_jd(birth_datetime, event_place.timezone)
  tithi_info = get_tithi_at_time(jd_ut, event_place)
  nakshatra_info = get_nakshatra_at_time(jd_ut, event_place)
  masa_info = get_masa_at_time(jd_ut, event_place, amanta = _calendar_is_amanta(calendar_system))
  event_local_date = _local_date_from_jd_utc(jd_ut, event_place.timezone)

  if target_year is not None:
    cursor = _dt_date(int(target_year), 1, 1) - _dt_timedelta(days = 1)
    max_days = 370
  elif search_from_date is not None:
    cursor = _dt_date.fromisoformat(search_from_date) if isinstance(search_from_date, str) else search_from_date
    max_days = 500
  else:
    cursor = _dt_date.today()
    max_days = 500

  mode = (mode or "nakshatra").lower()
  if mode not in ("tithi", "nakshatra", "both"):
    raise ValueError("Unsupported janmadinam mode")

  observance = {}
  if mode in ("tithi", "both"):
    observance["tithi"] = _find_sunrise_observance(
      tithi_info["tithi_number"],
      "tithi",
      cursor,
      performance_place,
      max_search_days = max_days,
      duplicate_sunrise_rule = duplicate_sunrise_rule,
    )
  if mode in ("nakshatra", "both"):
    observance["nakshatra"] = _find_sunrise_observance(
      nakshatra_info["nakshatra_number"],
      "nakshatra",
      cursor,
      performance_place,
      max_search_days = max_days,
      duplicate_sunrise_rule = duplicate_sunrise_rule,
    )

  selected_observance = observance if mode == "both" else observance[mode]
  return {
    "event": "janmadinam",
    "mode": mode,
    "input": {
      "birth_datetime": birth_datetime,
      "event_location": _place_payload(event_place),
      "performance_location": _place_payload(performance_place),
      "target_year": target_year,
      "search_from_date": cursor.isoformat(),
      "calendar_system": calendar_system,
      "duplicate_sunrise_rule": duplicate_sunrise_rule,
    },
    "reference": {
      "birth_tithi_number": tithi_info["tithi_number"],
      "birth_tithi_name": tithi_info["tithi_name"],
      "birth_paksha": tithi_info["paksha"],
      "birth_tithi_in_paksha": tithi_info["tithi_in_paksha"],
      "birth_nakshatra_number": nakshatra_info["nakshatra_number"],
      "birth_nakshatra_name": nakshatra_info["nakshatra_name"],
      "masa_number": masa_info["masa_number"],
      "masa_name": masa_info["masa_name"],
      "masa_type": masa_info["masa_type"],
      "event_local_date": event_local_date.isoformat(),
    },
    "observance": selected_observance,
    "requires_pandit_confirmation": any(item.get("requires_pandit_confirmation") for item in observance.values()),
    "warnings": sorted({warning for item in observance.values() for warning in item.get("warnings", [])}),
  }

def samvatsara(jd, maasa_num):
  kali = elapsed_year(jd, maasa_num)[0]
  # Change 14 to 0 for North Indian tradition
  # See the function "get_Jovian_Year_name_south" in pancanga.pl
  if kali >= 4009:    kali = (kali - 14) % 60
  samvat = (kali + 27 + int((kali * 211 - 108) / 18000)) % 60
  return samvat

def ritu(masa_num):
  """0 = Vasanta,...,5 = Shishira"""
  return (masa_num - 1) // 2

def day_duration(jd, place):
  srise = sunrise(jd, place)[0]  # julian day num
  sset = sunset(jd, place)[0]    # julian day num
  diff = (sset - srise) * 24     # In hours
  return [diff, to_dms(diff)]

def _sunrise_ut(jd, place):
  lat, lon, tz = place
  return swe.rise_trans(jd - tz/24, swe.SUN, geopos = (lon, lat, 0), rsmi = _sun_rise_flags + swe.CALC_RISE)[1][0]

def _sunset_ut(jd, place):
  lat, lon, tz = place
  return swe.rise_trans(jd - tz/24, swe.SUN, geopos = (lon, lat, 0), rsmi = _sun_rise_flags + swe.CALC_SET)[1][0]

def night_duration(jd, place):
  sset = _sunset_ut(jd, place)
  next_srise = _sunrise_ut(jd + 1, place)
  diff = (next_srise - sset) * 24
  return [diff, to_dms(diff)]

def _day_window(jd, place):
  srise = sunrise(jd, place)[0]
  sset = sunset(jd, place)[0]
  next_srise = sunrise(jd + 1, place)[0]
  return srise, sset, next_srise

def _interval_to_local_time(jd, start_jd, end_jd):
  return [to_dms((start_jd - jd) * 24), to_dms((end_jd - jd) * 24)]

def _daytime_octant_interval(jd, place, segment_number):
  srise, sset, _ = _day_window(jd, place)
  day_octant = (sset - srise) / 8.0
  start = srise + (segment_number - 1) * day_octant
  end = start + day_octant
  return [start, end]

def _day_muhurta_interval(jd, place, segment_number):
  srise, sset, _ = _day_window(jd, place)
  day_muhurta = (sset - srise) / 15.0
  start = srise + (segment_number - 1) * day_muhurta
  end = start + day_muhurta
  return [start, end]

def _night_muhurta_interval(jd, place, segment_number):
  _, sset, next_srise = _day_window(jd, place)
  night_muhurta = (next_srise - sset) / 15.0
  start = sset + (segment_number - 1) * night_muhurta
  end = start + night_muhurta
  return [start, end]

def day_muhurta(jd, place):
  srise, sset, _ = _day_window(jd, place)
  return (sset - srise) / 15.0

def night_muhurta(jd, place):
  _, sset, next_srise = _day_window(jd, place)
  return (next_srise - sset) / 15.0

def brahma_muhurta(jd, place, mode = 'traditional'):
  if _resolve_rise_set_mode(mode) == 'provider_compatible':
    _, sset, next_srise = _day_window(jd, place)
    night_muhurta = (next_srise - sset) / 15.0
    start = next_srise - 2 * night_muhurta
    end = next_srise - night_muhurta
    return _interval_to_local_time(jd, start, end)
  start, end = _night_muhurta_interval(jd, place, 14)
  return _interval_to_local_time(jd, start, end)

def pratah_sandhya(jd, place):
  start, end = _night_muhurta_interval(jd, place, 15)
  return _interval_to_local_time(jd, start, end)

def nishita_muhurta(jd, place):
  start, end = _night_muhurta_interval(jd, place, 8)
  return _interval_to_local_time(jd, start, end)

def vijaya_muhurta(jd, place):
  start, end = _day_muhurta_interval(jd, place, 11)
  return _interval_to_local_time(jd, start, end)

_DAY_CHOGHADIYA = [
  ['Udveg', 'Char', 'Labh', 'Amrit', 'Kaal', 'Shubh', 'Rog', 'Udveg'],
  ['Amrit', 'Kaal', 'Shubh', 'Rog', 'Udveg', 'Char', 'Labh', 'Amrit'],
  ['Rog', 'Udveg', 'Char', 'Labh', 'Amrit', 'Kaal', 'Shubh', 'Rog'],
  ['Labh', 'Amrit', 'Kaal', 'Shubh', 'Rog', 'Udveg', 'Char', 'Labh'],
  ['Shubh', 'Rog', 'Udveg', 'Char', 'Labh', 'Amrit', 'Kaal', 'Shubh'],
  ['Char', 'Labh', 'Amrit', 'Kaal', 'Shubh', 'Rog', 'Udveg', 'Char'],
  ['Kaal', 'Shubh', 'Rog', 'Udveg', 'Char', 'Labh', 'Amrit', 'Kaal'],
]

_NIGHT_CHOGHADIYA = [
  ['Shubh', 'Amrit', 'Char', 'Rog', 'Kaal', 'Labh', 'Udveg', 'Shubh'],
  ['Char', 'Rog', 'Kaal', 'Labh', 'Udveg', 'Shubh', 'Amrit', 'Char'],
  ['Kaal', 'Labh', 'Udveg', 'Shubh', 'Amrit', 'Char', 'Rog', 'Kaal'],
  ['Udveg', 'Shubh', 'Amrit', 'Char', 'Rog', 'Kaal', 'Labh', 'Udveg'],
  ['Amrit', 'Char', 'Rog', 'Kaal', 'Labh', 'Udveg', 'Shubh', 'Amrit'],
  ['Rog', 'Kaal', 'Labh', 'Udveg', 'Shubh', 'Amrit', 'Char', 'Rog'],
  ['Labh', 'Udveg', 'Shubh', 'Amrit', 'Char', 'Rog', 'Kaal', 'Labh'],
]

_AUSPICIOUS_CHOGHADIYA = ('Amrit', 'Shubh', 'Labh', 'Char')

_TRIKALAM_SEGMENTS = {
  'rahu': [8, 2, 7, 5, 6, 4, 3],
  'yamaganda': [5, 4, 3, 2, 1, 7, 6],
  'gulika': [7, 6, 5, 4, 3, 2, 1],
}

NAKSHATRA_INTERVAL_POLICIES = {
    "amrit_kalam": {
        "duration_fraction": 4.0 / 60.0,
        "allow_overflow": True,
        "offsets": {
            # Standard classical starting Ghatis (e.g., Ashwini = 42, Bharani = 48)
            1: 42.0 / 60.0,
            2: 48.0 / 60.0,
            3: 54.0 / 60.0,
            4: 52.0 / 60.0,
            5: 43.0 / 60.0,
            6: 38.0 / 60.0,
            7: 44.0 / 60.0,
            8: 42.0 / 60.0,
            9: 48.0 / 60.0,
            10: 54.0 / 60.0,
            11: 48.0 / 60.0,
            12: 44.0 / 60.0,
            13: 43.0 / 60.0,
            14: 38.0 / 60.0,
            15: 38.0 / 60.0,
            16: 38.0 / 60.0,
            17: 28.0 / 60.0,
            18: 38.0 / 60.0,
            19: 73.0 / 60.0, # Moola starts late
            20: 44.0 / 60.0,
            21: 44.0 / 60.0,
            22: 28.0 / 60.0,
            23: 28.0 / 60.0,
            24: 44.0 / 60.0,
            25: 40.0 / 60.0,
            26: 48.0 / 60.0,
            27: 54.0 / 60.0,
        },
    },
    "varjyam": {
        "duration_fraction": 4.0 / 60.0,
        "allow_overflow": True,
        "offsets": {
            # This Varjyam block from your snippet is correct
            1: 50.0 / 60.0,
            2: 24.0 / 60.0,
            3: 30.0 / 60.0,
            4: 40.0 / 60.0,
            5: 14.0 / 60.0,
            6: 21.0 / 60.0,
            7: 30.0 / 60.0,
            8: 20.0 / 60.0,
            9: 32.0 / 60.0,
            10: 30.0 / 60.0,
            11: 20.0 / 60.0,
            12: 18.0 / 60.0,
            13: 21.0 / 60.0,
            14: 20.0 / 60.0,
            15: 14.0 / 60.0,
            16: 14.0 / 60.0,
            17: 10.0 / 60.0,
            18: 14.0 / 60.0,
            19: 56.0 / 60.0,
            20: 24.0 / 60.0,
            21: 20.0 / 60.0,
            22: 10.0 / 60.0,
            23: 10.0 / 60.0,
            24: 18.0 / 60.0,
            25: 16.0 / 60.0,
            26: 24.0 / 60.0,
            27: 30.0 / 60.0,
        },
    },
}
def _nakshatra_end_jd(base_jd, end_time):
  return base_jd + from_dms(*end_time) / 24.0

def _nakshatra_end_events(jd, place, search_days = 2):
  end_events = {}
  for offset in range(-search_days, search_days + 1):
    base_jd = jd + offset
    nak = nakshatra(base_jd, place)
    for index_position, end_position in [(0, 1), (2, 3)]:
      if len(nak) > end_position:
        end_jd = _nakshatra_end_jd(base_jd, nak[end_position])
        key = round(end_jd, 12)
        end_events[key] = [int(nak[index_position]), end_jd]
  return [end_events[key] for key in sorted(end_events)]

def _relevant_nakshatra_intervals(jd, place, search_days = 2):
  day_start, _, day_end = _day_window(jd, place)
  end_events = _nakshatra_end_events(jd, place, search_days)
  current_index = None
  for index, event in enumerate(end_events):
    if event[1] > day_start:
      current_index = index
      break

  if current_index is None or current_index < 1:
    raise ValueError('Insufficient nakshatra boundaries for requested day window')

  intervals = []
  previous_index = current_index - 1
  if previous_index >= 1:
    intervals.append({
      'nakshatra_index': end_events[previous_index][0],
      'start_jd': end_events[previous_index - 1][1],
      'end_jd': end_events[previous_index][1],
    })

  index = current_index
  while index < len(end_events):
    start_jd = end_events[index - 1][1]
    if start_jd >= day_end:
      break
    intervals.append({
      'nakshatra_index': end_events[index][0],
      'start_jd': start_jd,
      'end_jd': end_events[index][1],
    })
    index += 1

  return intervals

def _nakshatra_interval_events(jd, place, event_type):
  policy = NAKSHATRA_INTERVAL_POLICIES[event_type]
  day_start, _, day_end = _day_window(jd, place)
  intervals = []
  for interval in _relevant_nakshatra_intervals(jd, place):
    nk_index = interval['nakshatra_index']
    nk_start = interval['start_jd']
    nk_end = interval['end_jd']
    nk_duration = nk_end - nk_start
    start_jd = nk_start + policy['offsets'][nk_index] * nk_duration
    end_jd = start_jd + policy['duration_fraction'] * nk_duration
    if not (end_jd <= day_start or start_jd >= day_end):
      intervals.append([start_jd, end_jd])
  return intervals

def choghadiya(jd, place):
  weekday = vaara(jd)
  srise, sset, next_srise = _day_window(jd, place)

  day_interval = (sset - srise) / 8
  night_interval = (next_srise - sset) / 8

  day = []
  for index in range(8):
    start = srise + index * day_interval
    end = start + day_interval
    name = _DAY_CHOGHADIYA[weekday][index]
    day.append({
      'name': name,
      'start': to_dms((start - jd) * 24),
      'end': to_dms((end - jd) * 24),
      'is_auspicious': name in _AUSPICIOUS_CHOGHADIYA,
    })

  night = []
  for index in range(8):
    start = sset + index * night_interval
    end = start + night_interval
    name = _NIGHT_CHOGHADIYA[weekday][index]
    night.append({
      'name': name,
      'start': to_dms((start - jd) * 24),
      'end': to_dms((end - jd) * 24),
      'is_auspicious': name in _AUSPICIOUS_CHOGHADIYA,
    })

  return {'day': day, 'night': night}

# The day duration is divided into 8 parts
# Similarly night duration
def gauri_chogadiya(jd, place):
  lat, lon, tz = place
  tz = place.timezone
  srise = swe.rise_trans(jd - tz/24, swe.SUN, geopos = (lon, lat, 0), rsmi = _sun_rise_flags + swe.CALC_RISE)[1][0]
  sset = swe.rise_trans(jd - tz/24, swe.SUN, geopos = (lon, lat, 0), rsmi = _sun_rise_flags + swe.CALC_SET)[1][0]
  day_dur = (sset - srise)

  end_times = []
  for i in range(1, 9):
    end_times.append(to_dms((srise + (i * day_dur) / 8 - jd) * 24 + tz))

  # Night duration = time from today's sunset to tomorrow's sunrise
  srise = swe.rise_trans((jd + 1) - tz/24, swe.SUN, geopos = (lon, lat, 0), rsmi = _sun_rise_flags + swe.CALC_RISE)[1][0]
  night_dur = (srise - sset)
  for i in range(1, 9):
    end_times.append(to_dms((sset + (i * night_dur) / 8 - jd) * 24 + tz))

  return end_times

def trikalam(jd, place, option='rahu'):
  weekday = vaara(jd)
  start_time, end_time = _daytime_octant_interval(jd, place, _TRIKALAM_SEGMENTS[option][weekday])
  return _interval_to_local_time(jd, start_time, end_time)

rahu_kalam = lambda jd, place: trikalam(jd, place, 'rahu')
yamaganda_kalam = lambda jd, place: trikalam(jd, place, 'yamaganda')
gulika_kalam = lambda jd, place: trikalam(jd, place, 'gulika')

def durmuhurtam(jd, place):
  lat, lon, tz = place
  tz = place.timezone

  # Night = today's sunset to tomorrow's sunrise
  sset = swe.rise_trans(jd - tz/24, swe.SUN, geopos = (lon, lat, 0), rsmi = _sun_rise_flags + swe.CALC_SET)[1][0]
  srise = swe.rise_trans((jd + 1) - tz/24, swe.SUN, geopos = (lon, lat, 0), rsmi = _sun_rise_flags + swe.CALC_RISE)[1][0]
  night_dur = (srise - sset)

  # Day = today's sunrise to today's sunset
  srise = swe.rise_trans(jd - tz/24, swe.SUN, geopos = (lon, lat, 0), rsmi = _sun_rise_flags + swe.CALC_RISE)[1][0]
  day_dur = (sset - srise)

  weekday = vaara(jd)

  # There is one durmuhurtam on Sun, Wed, Sat; the rest have two
  offsets = [[10.4, 0.0],  # Sunday
             [6.4, 8.8],   # Monday
             [2.4, 4.8],   # Tuesday, [day_duration , night_duration]
             [5.6, 0.0],   # Wednesday
             [4.0, 8.8],   # Thursday
             [2.4, 6.4],   # Friday
             [1.6, 0.0]]   # Saturday

  # second durmuhurtam of tuesday uses night_duration instead of day_duration
  dur = [day_dur, day_dur]
  base = [srise, srise]
  if weekday == 2:  dur[1] = night_dur; base[1] = sset

  # compute start and end timings
  start_times = [0, 0]
  end_times = [0, 0]
  for i in range(0, 2):
    offset = offsets[weekday][i]
    if offset != 0.0:
      start_times[i] = base[i] + dur[i] * offsets[weekday][i] / 12
      end_times[i] = start_times[i] + day_dur * 0.8 / 12

      # convert to local time
      start_times[i] = (start_times[i] - jd) * 24 + tz
      end_times[i] = (end_times[i] - jd) * 24 + tz

  return [start_times, end_times]  # in decimal hours

def abhijit_muhurta(jd, place):
  """Abhijit muhurta is the 8th muhurta (middle one) of the 15 muhurtas
  during the day_duration (~12 hours)"""
  start_time, end_time = _day_muhurta_interval(jd, place, 8)
  return [(start_time - jd) * 24, (end_time - jd) * 24]

def amrit_kalam(jd, place):
  return _nakshatra_interval_events(jd, place, 'amrit_kalam')

def varjyam(jd, place):
  return _nakshatra_interval_events(jd, place, 'varjyam')

# 'jd' can be any time: ex, 2015-09-19 14:20 UTC
# today = swe.julday(2015, 9, 19, 14 + 20./60)
def planetary_positions(jd, place):
  """Computes instantaneous planetary positions
     (i.e., which celestial object lies in which constellation)

     Also gives the nakshatra-pada division
   """
  jd_ut = jd - place.timezone / 24.

  positions = []
  for planet in planet_list:
    if planet != swe.KETU:
      planet_long = planet_longitude(jd_ut, planet)
    else: # Ketu
      planet_long = ketu(planet_longitude(jd_ut, swe.RAHU))

    # 12 zodiac signs span 360°, so each one takes 30°
    # 0 = Mesha, 1 = Vrishabha, ..., 11 = Meena
    constellation = int(planet_long / 30)
    coordinates = to_dms(planet_long % 30)
    positions.append([planet, constellation, coordinates, nakshatra_pada(planet_long)])

  return positions

def ascendant(jd, place):
  """Lagna (=ascendant) calculation at any given time & place"""
  lat, lon, tz = place
  jd_utc = jd - (tz / 24.)
  set_ayanamsa_mode() # needed for swe.houses_ex()

  # returns two arrays, cusps and ascmc, where ascmc[0] = Ascendant
  lagna = swe.houses_ex(jd_utc, lat, lon, flags = swe.FLG_SIDEREAL)[1][0]
  # 12 zodiac signs span 360°, so each one takes 30°
  # 0 = Mesha, 1 = Vrishabha, ..., 11 = Meena
  constellation = int(lagna / 30)
  coordinates = to_dms(lagna % 30)

  reset_ayanamsa_mode()
  return [constellation, coordinates, nakshatra_pada(lagna)]

# http://www.oocities.org/talk2astrologer/LearnAstrology/Details/Navamsa.html
# Useful for making D9 divisional chart
def navamsa_from_long(longitude):
  """Calculates the navamsa-sign in which given longitude falls
  0 = Aries, 1 = Taurus, ..., 11 = Pisces
  """
  one_pada = (360 / (12 * 9))  # There are also 108 navamsas
  one_sign = 12 * one_pada    # = 40 degrees exactly
  signs_elapsed = longitude / one_sign
  fraction_left = signs_elapsed % 1
  return int(fraction_left * 12)

def navamsa(jd, place):
  """Calculates navamsa of all planets"""
  jd_utc = jd - place.timezone / 24.

  positions = []
  for planet in planet_list:
    if planet != swe.KETU:
      nirayana_long = planet_longitude(jd_utc, planet)
    else: # Ketu
      nirayana_long = ketu(planet_longitude(jd_utc, swe.RAHU))

    positions.append([planet, navamsa_from_long(nirayana_long)])

  return positions

# ----- TESTS ------
def all_tests():
  print(sys._getframe().f_code.co_name)
  print(moonrise(date2, bangalore)) # Expected: 11:32:04
  print(moonset(date2, bangalore))  # Expected: 24:8:47
  print(sunrise(date2, bangalore)[1])  # Expected:  6:49:47
  print(sunset(date2, bangalore)[1])   # Expected: 18:10:25
  assert(vaara(date2) == 5)
  print(sunrise(date4, shillong)[1])   # On this day, Nakshatra and Yoga are skipped!
  assert(karana(date2, helsinki) == [14, [12, 54, 20]])   # Expected: 14, Vanija, ends 12:54:20
  return

def tithi_tests():
  print(sys._getframe().f_code.co_name)
  feb3 = gregorian_to_jd(Date(2013, 2, 3))
  apr24 = gregorian_to_jd(Date(2010, 4, 24))
  apr19 = gregorian_to_jd(Date(2013, 4, 19))
  apr20 = gregorian_to_jd(Date(2013, 4, 20))
  apr21 = gregorian_to_jd(Date(2013, 4, 21))
  print(tithi(date1, bangalore))  # Expected: krishna ashtami (23), ends at 27:07:38
  print(tithi(date2, bangalore))  # Expected: Saptami, ends at 16:24:19
  print(tithi(date3, bangalore))  # Expected: Krishna Saptami, ends at 25:03:30
  print(tithi(date2, helsinki))   # Expected: Shukla saptami until 12:54:19
  print(tithi(apr24, bangalore))  # Expected: [10, [6,9,29], 11, [27, 33, 58]]
  print(tithi(feb3, bangalore))   # Expected: [22, [8,14,6], 23, [30, 33, 17]]
  print(tithi(apr19, helsinki))   # Expected: [9, [28, 45, 0]]
  print(tithi(apr20, helsinki))   # Expected: [10, [29, 22, 7]]
  print(tithi(apr21, helsinki))   # Expected: [10, [5, 22, 6]]
  return

def nakshatra_tests():
  print(sys._getframe().f_code.co_name)
  print(nakshatra(date1, bangalore))  # Expected: 27 (Revati), ends at 17:06:37
  print(nakshatra(date2, bangalore))  # Expected: 27 (Revati), ends at 19:23:09
  print(nakshatra(date3, bangalore))  # Expecred: 24 (Shatabhisha) ends at 26:32:43
  print(nakshatra(date4, shillong))   # Expected: [3, [5,1,14]] then [4,[26,31,13]]

  set_nakshatra_system('unequal')
  assert(nakshatra_pada(from_dms(5, 30)) == [1, 2]) # Ashwini
  assert(nakshatra_pada(from_dms(73, 19)) == [6, 4]) # Ardra
  assert(nakshatra_pada(from_dms(93, 20)) == [8, 1]) # Pushya
  assert(nakshatra_pada(from_dms(274, 0)) == [21, 3]) # Uttrashadha
  assert(nakshatra_pada(from_dms(347, 0)) == [27, 1]) # Revati 1
  assert(nakshatra_pada(from_dms(359, 59)) == [27, 4]) # Revati 4

  # Contrast b/w equal and unequal systems
  set_nakshatra_system('unequal')
  assert(nakshatra_pada(from_dms(23, 0)) == [3, 1]) # Krittika 1
  set_nakshatra_system('equal')
  assert(nakshatra_pada(from_dms(23, 0)) == [2, 3]) # Bharani 3

  set_nakshatra_system() # reset to default value

  return

def yoga_tests():
  print(sys._getframe().f_code.co_name)
  may22 = gregorian_to_jd(Date(2013, 5, 22))
  print(yoga(date3, bangalore))  # Expected: Vishkambha (1), ends at 22:59:45
  print(yoga(date2, bangalore))  # Expected: Siddha (21), ends at 29:10:56
  print(yoga(may22, helsinki))   # [16, [6,20,33], 17, [27,21,58]]

def masa_tests():
  print(sys._getframe().f_code.co_name)
  jd = gregorian_to_jd(Date(2013, 2, 10))
  aug17 = gregorian_to_jd(Date(2012, 8, 17))
  aug18 = gregorian_to_jd(Date(2012, 8, 18))
  sep19 = gregorian_to_jd(Date(2012, 9, 18))
  may20 = gregorian_to_jd(Date(2012, 5, 20))
  may21 = gregorian_to_jd(Date(2012, 5, 21))
  print(masa(jd, bangalore))     # Pusya (10)
  print(masa(aug17, bangalore))  # Shravana (5) amavasya
  print(masa(aug18, bangalore))  # Adhika Bhadrapada [6, True]
  print(masa(sep19, bangalore))  # Normal Bhadrapada [6, False]
  print(masa(may20, helsinki))   # Vaisakha [2]
  print(masa(may21, helsinki))   # Jyestha [3]
  apr17 = gregorian_to_jd(Date(2023, 4, 17)) # Purnimanta Vaisakha K12
  assert(masa(apr17, bangalore, amanta = False) == [2, False]) # Vaisakha
  assert(masa(apr17, bangalore, amanta = True) == [1, False]) # Caitra
  may21 = gregorian_to_jd(Date(2023, 5, 21)) # Jyeshtha S2
  assert(masa(may21, bangalore, amanta = False) == [3, False])
  assert(masa(may21, bangalore, amanta = True) == [3, False])
  feb21 = gregorian_to_jd(Date(2023, 2, 21)) # Phalguna S2
  assert(masa(feb21, bangalore, amanta = False) == [12, False])
  assert(masa(feb21, bangalore, amanta = True) == [12, False])
  mar15 = gregorian_to_jd(Date(2023, 3, 15)) # Phalguna K8 (amanta), Caitra K3 (purnimanta)
  assert(masa(mar15, bangalore, amanta = True) == [12, False])
  assert(masa(mar15, bangalore, amanta = False) == [1, False])

def ascendant_tests():
  print(sys._getframe().f_code.co_name)
  jd = swe.julday(2015, 9, 24, 23 + 38/60.)
  assert(ascendant(jd, bangalore) == [2, [4, 37, 10], [5, 4]])
  jd = swe.julday(2015, 9, 25, 13 + 29/60. + 13/3600.)
  assert(ascendant(jd, bangalore) == [8, [20, 23, 31], [20, 3]])

def navamsa_tests():
  print(sys._getframe().f_code.co_name)
  jd = swe.julday(2015, 9, 25, 13 + 29/60. + 13/3600.)
  nv = navamsa(jd, bangalore)
  expected = [[0, 11], [1, 5], [4, 1], [2, 2], [5, 4], [3, 10],
              [6, 4], [10, 11], [9, 5], [7, 10], [8, 10]]
  assert(nv == expected)


if __name__ == "__main__":
  import sys
  bangalore = Place(12.972, 77.594, +5.5)
  shillong = Place(25.569, 91.883, +5.5)
  helsinki = Place(60.17, 24.935, +2.0)
  date1 = gregorian_to_jd(Date(2009, 7, 15))
  date2 = gregorian_to_jd(Date(2013, 1, 18))
  date3 = gregorian_to_jd(Date(1985, 6, 9))
  date4 = gregorian_to_jd(Date(2009, 6, 21))
  apr_8 = gregorian_to_jd(Date(2010, 4, 8))
  apr_10 = gregorian_to_jd(Date(2010, 4, 10))
  all_tests()
  tithi_tests()
  nakshatra_tests()
  yoga_tests()
  masa_tests()
  ascendant_tests()
  navamsa_tests()
  # new_moon(jd)
