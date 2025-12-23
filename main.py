from service.service_factory import ServiceFactory
from gui.main_window import run_app

if __name__ == "__main__":
    # 初始化服务工厂
    ServiceFactory.initialize()
    run_app() 
