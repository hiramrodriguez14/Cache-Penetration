import sys
import array
import math
import csv
import hashlib

#Bloom filter for cache penetration in a data base.

#Bit array helper functions
def makeBitArray(bitSize, fill=0):
    intSize = bitSize >> 5  # number of 32-bit integers
    if bitSize & 31:        # if not multiple of 32
        intSize += 1
    if fill == 1:
        fill = 0xFFFFFFFF  # all bits set
    else:
        fill = 0x00000000  # all bits cleared
    bitArray = array.array('I')  # unsigned 32-bit int
    bitArray.extend((fill,) * intSize)
    return bitArray


def testBit(array_name, bit_num):
    record = bit_num >> 5
    offset = bit_num & 31
    mask = 1 << offset
    return array_name[record] & mask


def setBit(array_name, bit_num):
    record = bit_num >> 5
    offset = bit_num & 31
    mask = 1 << offset
    array_name[record] |= mask  # set the bit to 1


#first I will make a function to calculate the filter parameters m & k  with the false negative probability and number of elements.
#This function receives the probability and number of item and return the filter parameters
def bloom_helper(n, p):
  m = - (n*math.log(p)) / (math.log(2)**2);
  k = (m/n)*math.log(2)
  return int(m), int(k)

#Bloom filter class with the member variables and functions
class BloomFilter:
  def __init__(self, n, p):
    self.n = n
    self.p = p
    self.m, self.k = bloom_helper(n,p)
    self.bit_array = makeBitArray(self.m, 0)
    #print(f"Bloom filter creater with m = {self.m} bits and k={self.k} has functions")
  
  #This function hashes the email
  #Receives the email and returns a position in the bit array where a hash has to be adde dor it exists
  def hash_email(self, s:str):
    #first we will encod ethe string because the hash lib library only works with bytes
    data = s.encode("utf-8")

    #Because we don't have access in moodle to murmur library, we will use the hashlib  library and make double hashing
    #As i researched this is something that is quite done by different db engines like Postgre and it basically uses to two diferent hashes
    #to create i different functions in a for loop
    
    #first hash(sha3_256) and converts the email in a really big integer in bytes
    hash1_bytes = hashlib.sha3_256(data).digest()
    hash1 = int.from_bytes(hash1_bytes, byteorder="big")

    #second hash, same procedure as the first one
    hash2_bytes = hashlib.blake2b(data).digest()
    hash2 = int.from_bytes(hash2_bytes, byteorder="big")

    #Time for the double hashing
    for i in range(self.k):
        yield (hash1 + i * hash2) % self.m

  #Member functions
  #Add an email to the bloom_filter
  #Received the email
  def add(self, email):
      #Add an item to the bloom filter
      normalized = self.normalize(email)
      for i in self.hash_email(normalized):
        setBit(self.bit_array, i)
  
  #Normalizes the email to lower case
  def normalize(self, s: str) -> str:
    return s.strip().lower()
  
  #Check if an email is in the array 
  def exists(self, email):
      #Verify if the email probhably exists in the database
      normalized = self.normalize(email)
      for i in self.hash_email(normalized):
        if testBit(self.bit_array, i) == 0:
          return False
        
      return True
    
def main():
  if len(sys.argv) != 3:
    print("Usage: python3 cache_penetration.py db_input.csv db_check.csv")
    sys.exit(1)
    
  db_input = sys.argv[1]
  db_check = sys.argv[2]
  
  #Read email freom db input
  with open(db_input, newline = '') as f:
    reader = csv.reader(f)
    emails = [row[0].strip().lower() for row in reader if row]
    
  #Initial filter parameters
  n = len(emails) #number of items
  p = 0.0000001 #false positive rate
  
  bloom = BloomFilter(n, p)
  
  #Add all input emails to Bloom filter
  for email in emails:
    bloom.add(email)
    
  #Now check emails from db_check member function
  with open(db_check, newline='') as f:
    reader = csv.reader(f)
    next(reader, None)  
    for row in reader:
      if not row:
       continue
      email = row[0].strip()
      result = "Probably in the DB" if bloom.exists(email) else "Not in the DB" 
      print(f"{email},{result}")
      
      
if __name__ == "__main__":
    if len(sys.argv) > 1:
      main()

