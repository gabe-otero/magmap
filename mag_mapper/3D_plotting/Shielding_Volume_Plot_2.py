#System
import os
import sys
import getopt
#from xml.dom.xmlbuilder import _DOMInputSourceStringDataType

#Data
import pandas as pd
import datetime

#Analysis
import numpy as np
import scipy as sp
import scipy.signal as signal

#Plotting
import plotly
import plotly.express as px
import plotly.offline as po
import plotly.graph_objects as go

import plotly.io as pio
plotly_template = pio.templates["none"]
pio.renderers.default = "iframe_connected"

config = dict({
'scrollZoom': False,
'displayModeBar': True,
'editable': False
})

def main():
	global dataFile
	dataFile = ''



	if (os.path.exists("04-26-23gabe_HZfull1.h5") == True):
		with pd.HDFStore('04-26-23gabe_HZfull1.h5',  mode='r') as store:
			df=store['df']
	# If cooked data doesn't exist, open the raw.h5 file and cook it
	if (os.path.exists('04-26-23gabe_HZfull1.h5') == False):
		dataFile='/Users/gabeo/Documents/Snow/139La_3He/mag_mapper/HelmholtzCoils/04-26-23gabe_HZfull1.txt'

		names = ['X','Y','Z','Bx','By','Bz','B']
		dtype = {'X': 'float', 'Y': 'float', 'Z': 'float','Bx': 'float', 'By': 'float', 'Bz': 'float', 'B': 'float'}
		df=pd.read_csv(dataFile,header=23,names=names,skipfooter=1, dtype=dtype) #dtype = dtype #c engine does not support skipfooter ..

		df.to_hdf('04-26-23gabe_HZfull1.h5', key='df', mode='w')


	print(df)

	## Getting zero fields from multiple files, averaging

	filez0 = open('/Users/gabeo/Documents/Snow/139La_3He/mag_mapper/HelmholtzCoils/04-24-23gabe_HZzeroG_z0.txt', 'r').readlines()[:-1]
	header = np.loadtxt('/Users/gabeo/Documents/Snow/139La_3He/mag_mapper/HelmholtzCoils/04-24-23gabe_HZzeroG_z0.txt', skiprows=27, delimiter='\t', dtype='str', max_rows=1)
	print(header)
	zero0 = np.loadtxt(filez0, skiprows=28, delimiter=',')
	print(zero0)
	filez1 = open('/Users/gabeo/Documents/Snow/139La_3He/mag_mapper/HelmholtzCoils/04-24-23gabe_HZzeroG_z12.75.txt', 'r').readlines()[:-1]
	zero1 = np.loadtxt(filez1, skiprows=28, delimiter=',')
	print(zero1)
	filez2 = open('/Users/gabeo/Documents/Snow/139La_3He/mag_mapper/HelmholtzCoils/04-24-23gabe_HZzeroG_z25.5.txt', 'r').readlines()[:-1] ## last line of file is a string of when map was completed
	zero2 = np.loadtxt(filez2, skiprows=28, delimiter=',')
	filez3 = open('/Users/gabeo/Documents/Snow/139La_3He/mag_mapper/HelmholtzCoils/04-24-23gabe_HZzeroG_z38.25.txt', 'r').readlines()[:-1] 
	zero3 = np.loadtxt(filez3, skiprows=28, delimiter=',')
	filez4 = open('/Users/gabeo/Documents/Snow/139La_3He/mag_mapper/HelmholtzCoils/04-24-23gabe_HZzeroG_z51.txt', 'r').readlines()[:-1] 
	zero4 = np.loadtxt(filez4, skiprows=28, delimiter=',')

	zeros = np.asarray([zero0,zero1,zero2,zero3,zero4])
	Bx_zeros = zeros[:,3]
	By_zeros = zeros[:,4]
	Bz_zeros = zeros[:,5]
	zeroavgs = np.array([np.average(Bx_zeros),np.average(By_zeros),np.average(Bz_zeros)])

	## Magnetic field data is in dG -- Need to multiply by 10^(4) to convert to nT
	df['Bx']=100 * (df['Bx'] - zeroavgs[0])
	df['By']=100 * (df['By'] - zeroavgs[1])
	df['Bz']=100 * (df['Bz'] - zeroavgs[2])
	df['B'] =100 * df['B'] ## currently does not have zero offset taken into account!

	#y = df['Y'][df['Y'] == 0] ## try this for masking


	fig = go.Figure(data=go.Cone(x=df['X'], y=df['Y'], z=df['Z'], u=df['Bx'], v=df['By'], w=df['Bz'],sizemode="absolute",
    sizeref=max(df['B'])*0.5, ## try increasing this *2 factor
    anchor="tip"))

	fig.update_layout(scene=dict(aspectratio=dict(x=1, y=1, z=1)))

	fig.update_layout(height=700, width=1100,
		template='none',paper_bgcolor='rgba(256,256,256,0)',plot_bgcolor='rgba(256, 256, 256,0.9)',
		font_color="white", title_font_family="Helvetica",title_font_color="white",
		title_text="Testing 3d Plotting and mag. mapper<br>" + "Helmholtz coil, small volume along 0 point, 04/26/23 <br>") # names here


	outputPath='gabe3Dtest4.html'
	print(outputPath)
	figStyled = with_css_style(fig)

	with open(outputPath, 'w+') as outputFile:
		outputFile.write(figStyled)

	# with open(outputPath, 'w+') as outputFile:
	# 	columnFig.write_html(file=outputFile,include_plotlyjs='cdn',full_html=False)


def with_css_style(fig):
	plot_div = po.plot(fig, config=config,output_type = 'div',include_plotlyjs='cdn')

	header = """
	<!DOCTYPE HTML>
	<html>
	<head>
		<link rel="stylesheet" href="plotlypage.css" />
	</head>
	"""
	template = """
	<body>
	{plot_div:s}
	</body>
	<html>""".format(plot_div = plot_div)

	template=header+template
	return template

# from https://stackoverflow.com/questions/34235530/python-how-to-get-high-and-low-envelope-of-a-signal/34245942
def hl_envelopes_idx(s, dmin=1, dmax=1, split=False):
    """
    Input :
    s: 1d-array, data signal from which to extract high and low envelopes
    dmin, dmax: int, optional, size of chunks, use this if the size of the input signal is too big
    split: bool, optional, if True, split the signal in half along its mean, might help to generate the envelope in some cases
    Output :
    lmin,lmax : high/low envelope idx of input signal s
    """

    # locals min      
    lmin = (np.diff(np.sign(np.diff(s))) > 0).nonzero()[0] + 1 
    # locals max
    lmax = (np.diff(np.sign(np.diff(s))) < 0).nonzero()[0] + 1 
    

    if split:
        # s_mid is zero if s centered around x-axis or more generally mean of signal
        s_mid = np.mean(s) 
        # pre-sorting of locals min based on relative position with respect to s_mid 
        lmin = lmin[s[lmin]<s_mid]
        # pre-sorting of local max based on relative position with respect to s_mid 
        lmax = lmax[s[lmax]>s_mid]


    # global max of dmax-chunks of locals max 
    lmin = lmin[[i+np.argmin(s[lmin[i:i+dmin]]) for i in range(0,len(lmin),dmin)]]
    # global min of dmin-chunks of locals min 
    lmax = lmax[[i+np.argmax(s[lmax[i:i+dmax]]) for i in range(0,len(lmax),dmax)]]
    
    return lmin,lmax


if __name__ == "__main__":
	main()