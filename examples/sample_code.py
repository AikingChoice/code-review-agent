"""故意有问题的示例代码，用于测试审查 Agent。"""
def calc(a,b):
    result=a+b
    print("结果是: ",result)
    return result

def process_data(items):
    total=0
    for i in range(len(items)):
        total=total+items[i]
    return total

def risky_function(x):
    return 1/x

class test:
    pass

if __name__=="__main__":
    calc(1,2)
    process_data([1,2,3])
