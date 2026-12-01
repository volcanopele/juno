from __future__ import print_function
from builtins import input
import math
import spiceypy
from tkinter import filedialog as fd
import tkinter as tk
import os, sys, getopt
import kalasiris as isis
import pandas as pd

####################
###### README ######
####################

# TBD

###################################
###### LICENSE AND COPYRIGHT ######
###################################

# Copyright (C) 2026 Arizona Board of Regents on behalf of the Planetary
# Image Research Laboratory, Lunar and Planetary Laboratory at the
# University of Arizona.
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may not use
# this file except in compliance with the License. You may obtain a copy of the
# License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software distributed
# under the License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
# CONDITIONS OF ANY KIND, either express or implied. See the License for the
# specific language governing permissions and limitations under the License.

#######################
###### VARIABLES ######
#######################

# edit metakr to point to your Juno metakernel
metakr = '/Users/perry/Dropbox/Io/Juno/kernels/juno_latest.tm'
basemp = '/Users/perry/Dropbox/Io/map/Io_GalileoSSI-Voyager_Global_Mosaic_1km.cub'
sclkid = -61
scname = 'JUNO'
target = 'IO'
targid = 501
tarfrm = 'IAU_IO'
abcorr = 'LT+S'
jirmid = -61410
jrmfrm = 'JUNO_JIRAM_I'
lbandfrm = -61411
lbndnm = 'JUNO_JIRAM_I_LBAND'
mbandfrm = -61412
mbndnm = 'JUNO_JIRAM_I_MBAND'
specfrm = -61420
specnm = 'JUNO_JIRAM_S'
ifov = 0.000237767

# various parameters for the script
method = 'Intercept/Ellipsoid'
method2 = 'ELLIPSOID'
tdbfmt = 'YYYY MON DD HR:MN:SC.### TDB ::TDB'
xlsxmt = 'MM/DD/YYYY HR:MN:SC.###'
datefmt = 'YYYY-MM-DD'
timefmt = 'HR:MN:SC.###'
corloc = "SURFACE POINT"

delimiter=","

###########################
### INITALIZE FUNCTIONS ###
###########################
def specRadiance(latCorr,lonCorr,band,time):
	if band == "M":
		bandwidth = 0.4975
		bandRadiance = hotspotArray[9][i]
		background = hotspotArray[10][i]
		boxSize = hotspotArray[11][i]
	elif band == "L":
		bandwidth = 0.29
		bandRadiance = hotspotArray[12][i]
		background = hotspotArray[13][i]
		boxSize = hotspotArray[14][i]
		
	latitude = hotspotArray[5][i] + latCorr
	latitude *= spiceypy.rpd()
	longitude = 360 - hotspotArray[6][i] + lonCorr
	longitude *= spiceypy.rpd()
	
	spoint = spiceypy.srfrec(targid, longitude, latitude)
	
	(trgepc, srfvec, phase, incdnc, emissn) = spiceypy.ilumin(method2, target, time, tarfrm, abcorr, scname, spoint)
	ema = emissn * spiceypy.dpr()
	if ema > 88:
		ema = 88
		emissn = ema * spiceypy.rpd()
	inc = incdnc * spiceypy.dpr()
	pha = phase * spiceypy.dpr()
			
	alt = spiceypy.vnorm( srfvec )
		
	scale = alt * 0.237767
	
	rad = bandRadiance - background
	rad /= bandwidth
	rad = rad * math.pi
	rad = rad * math.pow(scale, 2)
	rad = rad / math.cos(emissn)
	rad /= 1000000000
	rad *= boxSize
	
	return [rad]

def coordinates(frmcode, tarfrm, trgepc, etStart, srfvec):
	# shape of M-band frame
	[shape, frame, bsight, nbounds, bounds] = spiceypy.getfov(frmcode, 20)
	
	# xform between spacecraft frame and M-band frame
	xform = spiceypy.pxfrm2(tarfrm, frame, trgepc, etStart)
	xformvec = spiceypy.mxv(xform, srfvec)
	
# 	xformvec[0] = xformvec[0] / xformvec[2]
# 	xformvec[1] = xformvec[1] / xformvec[2]
# 	xformvec[2] = xformvec[2] / xformvec[2]
	
	X = xformvec[1]
	Y = xformvec[0]
	Z = xformvec[2]
	return X, Y, Z

def latlonCalc(frmcode, X, Y, Z, trgepc):
	[shape, frame, bsight, nbounds, bounds] = spiceypy.getfov(frmcode, 20)
	
	dvec=[Y,X,Z]
	
	with spiceypy.no_found_check():
		[spoint, trgepc, srfvec, found] = spiceypy.sincpt(method2, target, et, tarfrm, abcorr, scname, frame, dvec)
		if found:
			[newLon, newLat, alti] = spiceypy.recpgr(target, spoint, radii[0], (radii[0]-radii[2])/radii[0])
			newLon *= spiceypy.dpr()
			newLat *= spiceypy.dpr()
			usable = True
		# if pixel doesn't intersect Io, set usable to false
		else:
			newLat = 0
			newLon = 0
			usable = False
	
	return newLat, newLon, usable
	
####################
### SCRIPT START ###
####################

# initialize spice files
spiceypy.furnsh( metakr )

# open file dialog. Select one or more label files as input.

# inputFile = fd.askopenfilename(title='Select Labels', filetypes=(('CSV files', '*.csv'), ('All files', '*.*')))
root = "/Users/perry/Dropbox/Io/Juno/publications/Paper5_Menagerie2/revisions"
inputFile = root + "/hs_input.csv"
inputFile = root + "/hs_input_v2.csv"
inputFile = root + "/pv150.csv"
outputFile = root + "/hs_output.csv"
outputFile = open( outputFile, 'w' )
if len(inputFile) == 0:
	sys.exit()
	
[num, radii] = spiceypy.bodvrd(target, 'RADII', 3)

print( "Detection ID", "Perijove", "Observation Time (UTC)", "Source ID", "Source Name", "Source Latitude", "Source Longitude", "Latitude (N)", "Latitude uncertainty (deg)", "Longitude (W 360)", "Longitude uncertainty (deg)", "L-band spectral radiance (GW/µm)", "L-band spectral radiance uncertainty (GW/µm)", "M-band spectral radiance (GW/µm)", "M-band spectral radiance uncertainty (GW/µm)", "SC Altitude (km)", "Pixel Scale (m)", "Emission Angle", "Incidence Angle", "Phase Angle", "L-band altitude", "L-band Emission Angle", file = outputFile, sep=',' )

hotspotArray = pd.read_csv(inputFile, header=None)

for i in range(0,len(hotspotArray.index)):
	if pd.isnull(hotspotArray[4][i]):
		sourceName = ""
	else:
		sourceName = str(hotspotArray[4][i])
		
	JRMID = str(hotspotArray[3][i])
	utctim = hotspotArray[2][i]
	et = spiceypy.str2et( utctim )
	
	if et > 735905775.2:
		et -= 0.62
	
	##############################
	# position error calculation #
	##############################
	latMeasured = hotspotArray[7][i]
	lonMeasured = hotspotArray[8][i]
	
	latCalculation = latMeasured * spiceypy.rpd()
	lonCalculation = 360 - lonMeasured
	lonCalculation = lonCalculation * spiceypy.rpd()
	
	spoint = spiceypy.srfrec(targid, lonCalculation, latCalculation)
	(trgepc, srfvec, phase, incdnc, emissn) = spiceypy.ilumin(method2, target, et, tarfrm, abcorr, scname, spoint)
	
	tablePhase = phase * spiceypy.dpr()
	tableIncidence = incdnc * spiceypy.dpr()
	tableEmission = emissn * spiceypy.dpr()
	alt = spiceypy.vnorm( srfvec )
	tableAlt = alt
	
	X, Y, Z = coordinates(mbandfrm, tarfrm, trgepc, et, srfvec)
	
	Y /= Z
	X /= Z
	Z /= Z
		
	latError = 0
	lonError = 0
	countError = 0
	
	# test to confirm that coordinates is accurate
	latCalcTest, lonCalcTest, usable = latlonCalc(mbandfrm, X, Y, Z, trgepc)
	
	# calculate error pixel size (0.1 for distant images, 3 pixels for flyby data)
	
	pixelError = math.log(alt)
	pixelError *= -0.465
	pixelError += 6.3993
	
	# actual calculations
	# 1,0
	xpos1 = X + ifov * 1 * pixelError
	ypos0 = Y
	latErrorTest, lonErrorTest, usable = latlonCalc(mbandfrm, xpos1, ypos0, Z, trgepc)
	if usable:
		latErrorTest = abs(latErrorTest - latCalcTest)	
		if lonErrorTest < 90 and lonCalcTest > 270:
			lonCalcTestTest = lonCalcTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTestTest)
		elif lonErrorTest > 270 and lonCalcTest < 90:
			lonErrorTest = lonErrorTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		else:
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		lonError += lonErrorTest
		latError += latErrorTest
		countError += 1
	
	# 1,-1	
	xpos1 = X + ifov * 1 * 0.7071067812 * pixelError
	ymin1 = Y + ifov * -1 * 0.7071067812 * pixelError
	latErrorTest, lonErrorTest, usable = latlonCalc(mbandfrm, xpos1, ymin1, Z, trgepc)
	if usable:
		latErrorTest = abs(latErrorTest - latCalcTest)	
		if lonErrorTest < 90 and lonCalcTest > 270:
			lonCalcTestTest = lonCalcTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTestTest)
		elif lonErrorTest > 270 and lonCalcTest < 90:
			lonErrorTest = lonErrorTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		else:
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		lonError += lonErrorTest
		latError += latErrorTest
		countError += 1
	
	# 0,-1	
	xpos0 = X
	ymin1 = Y + ifov * -1 * pixelError
	latErrorTest, lonErrorTest, usable = latlonCalc(mbandfrm, xpos0, ymin1, Z, trgepc)
	if usable:
		latErrorTest = abs(latErrorTest - latCalcTest)	
		if lonErrorTest < 90 and lonCalcTest > 270:
			lonCalcTestTest = lonCalcTest - 360
			lonErrorTest = abs(lonErrorTest - lonErrorTest)
		elif lonErrorTest > 270 and lonCalcTest < 90:
			lonErrorTest = lonErrorTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		else:
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		lonError += lonErrorTest
		latError += latErrorTest
		countError += 1

	# -1,-1	
	xmin1 = X + ifov * -1 * 0.7071067812 * pixelError
	ymin1 = Y + ifov * -1 * 0.7071067812 * pixelError
	latErrorTest, lonErrorTest, usable = latlonCalc(mbandfrm, xmin1, ymin1, Z, trgepc)
	if usable:
		latErrorTest = abs(latErrorTest - latCalcTest)	
		if lonErrorTest < 90 and lonCalcTest > 270:
			lonCalcTestTest = lonCalcTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTestTest)
		elif lonErrorTest > 270 and lonCalcTest < 90:
			lonErrorTest = lonErrorTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		else:
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		lonError += lonErrorTest
		latError += latErrorTest
		countError += 1
			
	# -1,0	
	xmin1 = X + ifov * -1 * pixelError
	ypos0 = Y
	latErrorTest, lonErrorTest, usable = latlonCalc(mbandfrm, xmin1, ypos0, Z, trgepc)
	if usable:
		latErrorTest = abs(latErrorTest - latCalcTest)	
		if lonErrorTest < 90 and lonCalcTest > 270:
			lonCalcTestTest = lonCalcTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTestTest)
		elif lonErrorTest > 270 and lonCalcTest < 90:
			lonErrorTest = lonErrorTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		else:
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		lonError += lonErrorTest
		latError += latErrorTest
		countError += 1
	
	# -1,1
	xmin1 = X + ifov * -1 * 0.7071067812 * pixelError
	ypos1 = Y + ifov * 1 * 0.7071067812 * pixelError
	latErrorTest, lonErrorTest, usable = latlonCalc(mbandfrm, xmin1, ypos1, Z, trgepc)
	if usable:
		latErrorTest = abs(latErrorTest - latCalcTest)	
		if lonErrorTest < 90 and lonCalcTest > 270:
			lonCalcTestTest = lonCalcTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTestTest)
		elif lonErrorTest > 270 and lonCalcTest < 90:
			lonErrorTest = lonErrorTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		else:
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		lonError += lonErrorTest
		latError += latErrorTest
		countError += 1
	
	# 0,1
	xpos0 = X
	ypos1 = Y + ifov * 1 * pixelError
	latErrorTest, lonErrorTest, usable = latlonCalc(mbandfrm, xpos0, ypos1, Z, trgepc)
	if usable:
		latErrorTest = abs(latErrorTest - latCalcTest)	
		if lonErrorTest < 90 and lonCalcTest > 270:
			lonCalcTestTest = lonCalcTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTestTest)
		elif lonErrorTest > 270 and lonCalcTest < 90:
			lonErrorTest = lonErrorTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		else:
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		lonError += lonErrorTest
		latError += latErrorTest
		countError += 1
	
	# 1,1
	xpos1 = X + ifov * 1 * 0.7071067812 * pixelError
	ypos1 = Y + ifov * 1 * 0.7071067812 * pixelError
	latErrorTest, lonErrorTest, usable = latlonCalc(mbandfrm, xpos1, ypos1, Z, trgepc)
	if usable:
		latErrorTest = abs(latErrorTest - latCalcTest)	
		if lonErrorTest < 90 and lonCalcTest > 270:
			lonCalcTestTest = lonCalcTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTestTest)
		elif lonErrorTest > 270 and lonCalcTest < 90:
			lonErrorTest = lonErrorTest - 360
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		else:
			lonErrorTest = abs(lonErrorTest - lonCalcTest)
		lonError += lonErrorTest
		latError += latErrorTest
		countError += 1
	
	if countError > 0:
		latError /= countError
		lonError /= countError
	else:
		latError = 0
		lonError = 0
	
	# first calculate the position of hot spot in JIRAM vector coordinates
	
	# adjust those vector coordinates eight ways, x number of pixels from the original coordinate
	
	# m-band calculations
	# columns 7-9
	if pd.isnull(hotspotArray[9][i]):
		mRadiance = ""
		mbandError = ""
	else:
		
		[mRadiance] = specRadiance(0,0,"M",et)
		
		# positional error calculations
		posError = 0
		countError = 0
		
		[errorpos1pos1] = specRadiance(0.7071,0.7071,"M",et)
		errorpos1pos1 = abs(errorpos1pos1 - mRadiance)
		if abs(errorpos1pos1) > 0:
			posError += errorpos1pos1
			countError += 1
		
		[errorpos1min1] = specRadiance(0.7071,-0.7071,"M",et)
		errorpos1min1 = abs(errorpos1min1 - mRadiance)
		if abs(errorpos1min1) > 0:
			posError += errorpos1min1
			countError += 1
		
		[errormin1pos1] = specRadiance(-0.7071,0.7071,"M",et)
		errormin1pos1 = abs(errormin1pos1 - mRadiance)
		if abs(errormin1pos1) > 0:
			posError += errormin1pos1
			countError += 1
		
		[errormin1min1] = specRadiance(-0.7071,-0.7071,"M",et)
		errormin1min1 = abs(errormin1min1 - mRadiance)
		if abs(errormin1min1) > 0:
			posError += errormin1min1
			countError += 1
				
		[errorpos1pos0] = specRadiance(1,0,"M",et)
		errorpos1pos0 = abs(errorpos1pos0 - mRadiance)
		if abs(errorpos1min1) > 0:
			posError += errorpos1pos0
			countError += 1
		
		[errorpos0min1] = specRadiance(0,1,"M",et)
		errorpos0min1 = abs(errorpos0min1 - mRadiance)
		if abs(errorpos0min1) > 0:
			posError += errorpos0min1
			countError += 1
			
		[errormin1pos0] = specRadiance(-1,0,"M",et)
		errormin1pos0 = abs(errormin1pos0 - mRadiance)
		if abs(errormin1pos0) > 0:
			posError += errormin1pos0
			countError += 1
			
		[errorpos0pos1] = specRadiance(0,1,"M",et)
		errorpos0pos1 = abs(errorpos0pos1 - mRadiance)
		if abs(errorpos0pos1) > 0:
			posError += errorpos0pos1
			countError += 1
			
		posError /= countError
		
		# nominal error
		# We presume that there are multiple potential sources of uncertainty
		# We find that this uncertainty decreases as thermal emission increases, so 
		# the most common source of error is due to instrument noise, which is a bigger 
		# factor for faint hot spots, while bright hot spots have much less variation from 
		# measurment to measurement
		# boxRadError = 0.0721 * math.pow(mRadiance,0.4921)
		boxRadError = mRadiance * 0.0542 * math.pow(mRadiance,-0.397)
		# boxRadError = mRadiance * 0.1
		
		if posError > boxRadError:
			mbandError = posError
		else:
			mbandError = boxRadError
			
	# l-band calculations
	
	# columns 10-12
	if pd.isnull(hotspotArray[12][i]):
		lRadiance = ""
		lbandError = ""
		emil = ""
		altl = ""
	else:
		if pd.isnull(hotspotArray[15][i]):
			lBandTime = hotspotArray[2][i]
		else:
			lBandTime = hotspotArray[15][i]
		etLband = spiceypy.str2et( lBandTime )
	
		if et > 735905775.2:
			etLband -= 0.62
		
		(trgepcl, srfvecl, phasel, incdncl, emissnl) = spiceypy.ilumin(method2, target, etLband, tarfrm, abcorr, scname, spoint)
	
		emil = emissnl * spiceypy.dpr()
		altl = spiceypy.vnorm( srfvecl )
		
		[lRadiance] = specRadiance(0,0,"L",etLband)
		
		# positional error calculations
		posError = 0
		[errorpos1pos1] = specRadiance(0.7071,0.7071,"L",etLband)
		errorpos1pos1 = abs(errorpos1pos1 - lRadiance)
		posError = errorpos1pos1
		
		[errorpos1min1] = specRadiance(0.7071,-0.7071,"L",etLband)
		errorpos1min1 = abs(errorpos1min1 - lRadiance)
		if errorpos1min1 > posError:
			posError = errorpos1min1
		
		[errormin1pos1] = specRadiance(-0.7071,0.7071,"L",etLband)
		errormin1pos1 = abs(errormin1pos1 - lRadiance)
		if errormin1pos1 > posError:
			posError = errormin1pos1
		
		[errormin1min1] = specRadiance(-0.7071,-0.7071,"L",etLband)
		errormin1min1 = abs(errormin1min1 - lRadiance)
		if errormin1min1 > posError:
			posError = errormin1min1
				
		[errorpos1pos0] = specRadiance(1,0,"L",etLband)
		errorpos1pos0 = abs(errorpos1pos0 - lRadiance)
		if errorpos1pos0 > posError:
			posError = errorpos1pos0
		
		[errorpos0min1] = specRadiance(0,1,"L",etLband)
		errorpos0min1 = abs(errorpos0min1 - lRadiance)
		if errorpos0min1 > posError:
			posError = errorpos0min1
			
		[errormin1pos0] = specRadiance(-1,0,"L",etLband)
		errormin1pos0 = abs(errormin1pos0 - lRadiance)
		if errormin1pos0 > posError:
			posError = errormin1pos0
			
		[errorpos0pos1] = specRadiance(0,1,"L",etLband)
		errorpos0pos1 = abs(errorpos0pos1 - lRadiance)
		if errorpos0pos1 > posError:
			posError = errormin1pos0
		
		# box size error
		# boxRadError = 0.0721* math.pow(lRadiance,0.4921)
		boxRadError = lRadiance * 0.0542 * math.pow(lRadiance,-0.397)
		# boxRadError = lRadiance * 0.1
		
		# which is the larger potential error, position or box size, report the larger
		if posError > boxRadError:
			lbandError = posError
		else:
			lbandError = boxRadError

	
	print(str(hotspotArray[0][i]), str(hotspotArray[1][i]), str(hotspotArray[2][i]), JRMID, sourceName, str(hotspotArray[5][i]), str(hotspotArray[6][i]), str(latMeasured), str(latError), str(lonMeasured), str(lonError), str(lRadiance), str(lbandError), str(mRadiance), str(mbandError), str(tableAlt), "", str(tableEmission), str(tableIncidence), str(tablePhase), str(altl), str(emil), file = outputFile, sep=',')
		
outputFile.close()