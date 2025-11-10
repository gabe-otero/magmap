# Program to map magnetic fields.  Three main subroutines:
# 1) Move the probe via the serial port
# 2) Read the field from the mapper via serial port
# 3) Read the current from the power supply via NI-DAQmx #Not No More

import serial
import time
import datetime
import ctypes
import numpy
import os
import Initialize2 as Initialize

int32 = ctypes.c_long
uInt32 = ctypes.c_ulong
uInt64 = ctypes.c_ulonglong
float64 = ctypes.c_double
TaskHandle = uInt32

Resol=1574.803
taskHandle = TaskHandle(0)
taskHandle1 = TaskHandle(0)
taskHandle2 = TaskHandle(0)
taskHandle3 = TaskHandle(0)

nidaq = ctypes.windll.nicaiu
DAQmx_Val_Diff = 10106
DAQmx_Val_RSE = 10083
DAQmx_Val_Volts = 10348
DAQmx_Val_Rising = 10280
DAQmx_Val_FiniteSamps = 10178
DAQmx_Val_ContSamps = 10123
DAQmx_Val_GroupByChannel = 0
points=int32()
NumSamp=50000
mVperuT=10  
mVoffset=0.0000

def check_proceed():
    ContQ=input("\nOK to proceed??  (yes,no):  ")
    if ContQ!="y" and ContQ!="Y" and ContQ!="ye" and ContQ!="YE" and \
                ContQ!="yes" and ContQ!="YES" and ContQ!="Yes" and \
                ContQ!="1" and ContQ!="":
        exit_now(serM,taskHandle)
        raise RuntimeError("Aborting Run")

def check_outfile_exist(cfgData):
    if os.access(os.getcwd()+"\\Output Data\\"+cfgData.OutFile,os.F_OK):
        Cont2Q=input("\nOutput filename already exist.  \n"    \
                             "Should we proceed (existing file will be overwritten??)  "\
                             "(yes,no):  ")
        if Cont2Q!="y" and Cont2Q!="Y" and Cont2Q!="ye" and Cont2Q!="YE" and \
             Cont2Q!="yes" and Cont2Q!="YES" and Cont2Q!="Yes" and Cont2Q!="1" and \
             Cont2Q!="":
            exit_now(serM,taskHandle)
            raise RuntimeError("Aborting Run")

def move_read(x,y,z,serM,X0,Y0,Z0,cfgData):
    print("Previous Coordinates: "+str(X0)+", "+str(Y0)+", "+str(Z0))
    serM.flushOutput()
    serM.flushInput()
    print("Next Coordinates: "+str(x)+", "+str(y)+", "+str(z))
    print("\n")
    eachB=[[],[],[],[]]

    if not x - X0 == 0:
        print("moving x to " + str(x))
        move_probe(serM,"1",x)
    if not y - Y0 == 0:
        move_probe(serM,"2",y)
    if not z - Z0 == 0:
        move_probe(serM,"3",z)

    time.sleep(cfgData.tSettle)
    startT=time.clock()
    print("Moved probe, reading field...")
    
    Bx = get_field(0)
    By = get_field(1)
    Bz = get_field(2)
    ModB = numpy.sqrt(Bx*Bx+By*By+Bz*Bz)

    print("Calculated Fields")
    print(str(Bx)+", "+str(By)+", "+str(Bz)+", "+str(ModB))

    write_out(x,y,z,Bx,By,Bz,ModB,cfgData.OutFile)
    print("Wrote output")
    X0,Y0,Z0=x,y,z
    return X0,Y0,Z0

def move_probe(ser,MotNum,Dest):
    ser.write("E".encode())
    OUTBOUND = "IA" + MotNum + "M" + str(int(round(Dest*Resol))) + "\r"
    for letter in OUTBOUND:
        ser.write(letter.encode())
    time.sleep(.1)
    ser.write(",R".encode())
    """ Moves the probe to the new position via the serial port """
    b=""
    while b!="^".encode():
        b=ser.read()
    ser.write("C".encode())
        
def get_field(i):
    """ Gets the fields from the NI card """
    Initialize.CHK(nidaq.DAQmxCreateTask("",ctypes.byref(taskHandle)))
    Initialize.CHK(nidaq.DAQmxCreateAIVoltageChan(taskHandle,"Dev1/ai"+str(i),"",\
                                       DAQmx_Val_Diff,float64(-5.0),float64(5.0),\
                                       DAQmx_Val_Volts,None))
    Initialize.CHK(nidaq.DAQmxCfgInputBuffer(taskHandle, 0))
    Initialize.CHK(nidaq.DAQmxStartTask(taskHandle))
    print("Started Task!")
    
    NumSamp=50000
    data = numpy.zeros((NumSamp,),dtype=numpy.float64)
    Initialize.CHK(nidaq.DAQmxReadAnalogF64(taskHandle,NumSamp,float64(2.0),
            DAQmx_Val_GroupByChannel,data.ctypes.data,NumSamp,
            ctypes.byref(points),None))
    field=(numpy.average(data)-mVoffset) ##*1000/mVperuT
    print("Got Field!")
    
    nidaq.DAQmxStopTask(taskHandle)
    nidaq.DAQmxClearTask(taskHandle)
    print("Cleared Task!")
    return field


def write_out(x,y,z,Bx,By,Bz,ModB,OutFile):
    """ Writes the output to a file.  \
          The output is written comma-deliminated, as \
          'x,y,z,Bx,By,Bz,Mod(B)' """

    with open(os.getcwd()+"\\Output Data\\"+OutFile,"a") as f:
        f.write("%5.2f, %5.2f, %5.2f, %8.7f, %8.7f, %8.7f, %8.7f\n" #tells range
                %(x-cfgData.xTrans, y-cfgData.yTrans, z-cfgData.zTrans,\
                  Bx, By, Bz, ModB))

def exit_now(serM,taskHandle):
    """ Clears the serial ports and NI tasks"""
    if "serM" in locals():
        if (serM.isOpen()):
            serM.close()
        del serM
    nidaq.DAQmxStopTask(taskHandle)
    nidaq.DAQmxClearTask(taskHandle)  
    

if __name__=="__main__":
    print("Starting MAGPY Mapper v1.0")
    cfgData,cfgLines = Initialize.open_cfg()
    dataPoints = Initialize.make_dataPoints(cfgData)
    
    for i in cfgLines:
        print(i)
    print("\nExpected duration of mapping (including moving and reading):\n %(#)f" % \
           {'#': len(dataPoints)*(cfgData.tStep+cfgData.tSettle)*1.33/3600}+" hours")
    check_proceed()
    check_outfile_exist(cfgData)
    
    Initialize.write_header(cfgData,cfgLines)
    serM = Initialize.initialize(cfgData)
                
    serM.write("N".encode())
    serM.read()

    X0=0
    Y0=0
    Z0=0
    
    print("\nMAGPY Mapper is running.  Exiting this window will abort mapping...")
    for x,y,z in dataPoints:
        try:
            X0,Y0,Z0=move_read(x,y,z,serM,X0,Y0,Z0,cfgData)
        except:
            Date = datetime.datetime.fromtimestamp(time.mktime(
                datetime.datetime.now().timetuple())).ctime()
            with open(os.getcwd()+"\\Output Data\\"+cfgData.OutFile,"a") as f:
                f.write("Program quit at "+ str(Date))
                exit_now(serM,taskHandle)
            raise RuntimeError("Program Quit!")
    print("\nDone Mapping!")
    with open(os.getcwd()+"\\Output Data\\"+cfgData.OutFile,"a") as f:
                Date = datetime.datetime.fromtimestamp(time.mktime(
                    datetime.datetime.now().timetuple())).ctime()
                f.write("Program finished succesfully at "+str(Date))
    move_check(serM,0,0,0,False)
    kill=input("Press ENTER to exit.")
    exit_now(serM,(taskHandle1,taskHandle2,taskHandle3))
    



        
            
    
    

