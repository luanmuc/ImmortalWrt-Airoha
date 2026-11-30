# 只做一件事：把 rules.mk 展开后的实际编译变量打出来，
# 用来判断 ccache 到底有没有被挂到编译器前面。
# 不编译任何东西，所以几秒钟就能出结果。
include $(TOPDIR)/rules.mk

$(info ===== PROBE START =====)
$(info CONFIG_DEVEL=[$(CONFIG_DEVEL)])
$(info CONFIG_CCACHE=[$(CONFIG_CCACHE)])
$(info CONFIG_CCACHE_DIR=[$(CONFIG_CCACHE_DIR)])
$(info TARGET_CC=[$(TARGET_CC)])
$(info TARGET_CXX=[$(TARGET_CXX)])
$(info HOSTCC=[$(HOSTCC)])
$(info CCACHE_DIR=[$(CCACHE_DIR)])
$(info CCACHE_NOCOMPRESS=[$(CCACHE_NOCOMPRESS)])
$(info ===== PROBE END =====)

all: ;
