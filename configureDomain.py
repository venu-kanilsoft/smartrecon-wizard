import sys
import json
import requests


def configureDomain(domain, firstname, lastname, password, emailId):
    doc = {"email": emailId, "domain": domain, "first_name": firstname, "last_name": lastname, "password": password}
    print(doc)
    #resp = requests.post("http://127.0.0.1:8100/api/signup_partner", data=json.dumps(doc), verify=False, timeout=1200)
    resp = requests.post("http://web1:8100/api/signup_partner", data=json.dumps(doc), verify=False, timeout=1200)
    if int(resp.status_code / 100) != 2:
        print(resp.status_code)
        print(resp.text)
        print("Error while configuring domain, exited with status code %s" % resp.status_code)
    else:
        print("Domain Configured Successfully")


if __name__ == "__main__":
    if len(sys.argv) != 1:
        print("Invalid Arguments")
        sys.exit(0)
    #configureDomain(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
    configureDomain('smartrecon.com', 'smart', 'recon', 'admin@123', 'algo@smartrecon.com')
